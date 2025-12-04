from flask import Flask, request, jsonify
from flask_cors import CORS
import mysql.connector
from mysql.connector import Error
import os
from datetime import datetime
import uuid
import cv2
import numpy as np
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)

# Configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max

# Database configuration
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'database': os.getenv('DB_NAME', 'attendance_db')
}

def get_db_connection():
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        return connection
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/api/health', methods=['GET'])
def health_check():
    model_exists = os.path.exists('models/face_recognizer.pkl') or os.path.exists('models/embeddings.npy')
    return jsonify({
        'status': 'ok', 
        'message': 'Backend is running',
        'model_trained': model_exists
    })

@app.route('/api/students', methods=['GET'])
def get_students():
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute('SELECT * FROM students ORDER BY name')
    students = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return jsonify(students)

@app.route('/api/students', methods=['POST'])
def add_student():
    data = request.json
    name = data.get('name')
    student_id = data.get('student_id')
    
    if not name or not student_id:
        return jsonify({'error': 'Name and student_id required'}), 400
    
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    
    cursor = conn.cursor()
    try:
        cursor.execute(
            'INSERT INTO students (student_id, name) VALUES (%s, %s)',
            (student_id, name)
        )
        conn.commit()
        return jsonify({'message': 'Student added successfully', 'id': cursor.lastrowid})
    except Error as e:
        return jsonify({'error': str(e)}), 400
    finally:
        cursor.close()
        conn.close()

@app.route('/api/students/<int:student_id>', methods=['DELETE'])
def delete_student(student_id):
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    
    cursor = conn.cursor()
    try:
        # Check if student exists
        cursor.execute('SELECT student_id, name FROM students WHERE id = %s', (student_id,))
        student = cursor.fetchone()
        
        if not student:
            return jsonify({'error': 'Student not found'}), 404
        
        # Delete student (cascade will delete related records)
        cursor.execute('DELETE FROM students WHERE id = %s', (student_id,))
        conn.commit()
        
        return jsonify({'message': 'Student deleted successfully'})
    except Error as e:
        return jsonify({'error': str(e)}), 400
    finally:
        cursor.close()
        conn.close()

@app.route('/api/students/delete-all', methods=['DELETE'])
def delete_all_students():
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    
    cursor = conn.cursor()
    try:
        # Get count before deletion
        cursor.execute('SELECT COUNT(*) FROM students')
        count = cursor.fetchone()[0]
        
        # Delete all students (cascade will delete related records)
        cursor.execute('DELETE FROM students')
        conn.commit()
        
        return jsonify({
            'message': f'All {count} students deleted successfully',
            'deleted_count': count
        })
    except Error as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        cursor.close()
        conn.close()

@app.route('/api/upload', methods=['POST'])
def upload_images():
    if 'files' not in request.files:
        return jsonify({'error': 'No files provided'}), 400
    
    files = request.files.getlist('files')
    class_name = request.form.get('class_name', 'default')
    date = request.form.get('date', datetime.now().strftime('%Y-%m-%d'))
    
    job_id = str(uuid.uuid4())
    job_folder = os.path.join(app.config['UPLOAD_FOLDER'], job_id)
    os.makedirs(job_folder, exist_ok=True)
    
    saved_files = []
    for file in files:
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(job_folder, filename)
            file.save(filepath)
            saved_files.append(filename)
    
    return jsonify({
        'job_id': job_id,
        'files_uploaded': len(saved_files),
        'class_name': class_name,
        'date': date
    })

@app.route('/api/attendance', methods=['GET'])
def get_attendance():
    date = request.args.get('date')
    class_name = request.args.get('class_name')
    
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    
    cursor = conn.cursor(dictionary=True)
    query = 'SELECT * FROM attendance WHERE 1=1'
    params = []
    
    if date:
        query += ' AND date = %s'
        params.append(date)
    if class_name:
        query += ' AND class_name = %s'
        params.append(class_name)
    
    query += ' ORDER BY date DESC, timestamp DESC'
    cursor.execute(query, params)
    records = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return jsonify(records)

@app.route('/api/attendance/<int:attendance_id>', methods=['DELETE'])
def delete_attendance(attendance_id):
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    
    cursor = conn.cursor()
    try:
        cursor.execute('DELETE FROM attendance WHERE id = %s', (attendance_id,))
        conn.commit()
        
        if cursor.rowcount == 0:
            return jsonify({'error': 'Attendance record not found'}), 404
        
        return jsonify({'message': 'Attendance record deleted successfully'})
    except Error as e:
        return jsonify({'error': str(e)}), 400
    finally:
        cursor.close()
        conn.close()

@app.route('/api/attendance/delete-all', methods=['DELETE'])
def delete_all_attendance():
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    
    cursor = conn.cursor()
    try:
        # Get count before deletion
        cursor.execute('SELECT COUNT(*) FROM attendance')
        count = cursor.fetchone()[0]
        
        # Delete all attendance records
        cursor.execute('DELETE FROM attendance')
        conn.commit()
        
        return jsonify({
            'message': f'All {count} attendance records deleted successfully',
            'deleted_count': count
        })
    except Error as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        cursor.close()
        conn.close()

@app.route('/api/process', methods=['POST'])
def process_attendance():
    data = request.json
    job_id = data.get('job_id')
    
    if not job_id:
        return jsonify({'error': 'job_id required'}), 400
    
    job_folder = os.path.join(app.config['UPLOAD_FOLDER'], job_id)
    if not os.path.exists(job_folder):
        return jsonify({'error': 'Job not found'}), 404
    
    try:
        print(f"Processing job: {job_id}")
        
        # Import inference module
        from inference import AttendanceInference
        
        # Initialize inference
        print("Initializing face recognition model...")
        inference = AttendanceInference(
            model_path='models/face_recognizer.pkl',
            label_encoder_path='models/label_encoder.pkl',
            embeddings_path='models/embeddings.npy',
            labels_path='models/labels.npy'
        )
        
        # Get all images in job folder
        image_files = [
            os.path.join(job_folder, f) 
            for f in os.listdir(job_folder) 
            if f.lower().endswith(('.jpg', '.jpeg', '.png'))
        ]
        
        print(f"Found {len(image_files)} images to process")
        
        # Process images
        print("Processing images...")
        result = inference.process_batch(image_files)
        print(f"Detected students: {result['present']}")
        
        # Save attendance to database
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            class_name = data.get('class_name', 'default')
            date = data.get('date', datetime.now().strftime('%Y-%m-%d'))
            
            print(f"Saving attendance for class: {class_name}, date: {date}")
            
            # Build a map of student names to their max confidence
            student_confidence = {}
            for detection in result['detections']:
                name = detection['label']
                conf = detection['confidence']
                if name in student_confidence:
                    student_confidence[name] = max(student_confidence[name], conf)
                else:
                    student_confidence[name] = conf
            
            # Get all students from database
            cursor.execute('SELECT student_id, name FROM students')
            all_students = cursor.fetchall()
            
            present_names = set(result['present'])
            absent_students = []
            
            # Mark present students
            for student_name in result['present']:
                try:
                    # Get student_id from name
                    cursor.execute('SELECT student_id FROM students WHERE name = %s', (student_name,))
                    student = cursor.fetchone()
                    
                    if student:
                        student_id = student[0]
                        confidence = student_confidence.get(student_name, 0.9)
                        print(f"Marking {student_name} ({student_id}) as present with confidence {confidence:.2f}")
                        cursor.execute(
                            '''INSERT INTO attendance (student_id, name, class_name, date, status, confidence)
                               VALUES (%s, %s, %s, %s, 'present', %s)
                               ON DUPLICATE KEY UPDATE status='present', confidence=%s''',
                            (student_id, student_name, class_name, date, confidence, confidence)
                        )
                    else:
                        print(f"Warning: Student '{student_name}' not found in database")
                except Error as e:
                    print(f"Error saving attendance for {student_name}: {e}")
            
            # Mark absent students
            for student_id, student_name in all_students:
                if student_name not in present_names:
                    try:
                        print(f"Marking {student_name} ({student_id}) as absent")
                        cursor.execute(
                            '''INSERT INTO attendance (student_id, name, class_name, date, status, confidence)
                               VALUES (%s, %s, %s, %s, 'absent', NULL)
                               ON DUPLICATE KEY UPDATE status='absent', confidence=NULL''',
                            (student_id, student_name, class_name, date)
                        )
                        absent_students.append(student_name)
                    except Error as e:
                        print(f"Error saving absent status for {student_name}: {e}")
            
            conn.commit()
            cursor.close()
            conn.close()
            print("Attendance saved successfully")
            
            result['absent'] = absent_students
        else:
            print("Warning: Could not connect to database")
        
        return jsonify({
            'status': 'completed',
            'job_id': job_id,
            'present': result.get('present', []),
            'absent': result.get('absent', []),
            'detections': result['detections']
        })
        
    except Exception as e:
        print(f"Error processing attendance: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'status': 'failed',
            'error': str(e)
        }), 500

@app.route('/api/test-detection', methods=['POST'])
def test_detection():
    """Test face detection on an uploaded image"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if not file or not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file'}), 400
    
    try:
        from inference import AttendanceInference
        
        # Save temp file
        temp_path = os.path.join(app.config['UPLOAD_FOLDER'], 'temp_test.jpg')
        file.save(temp_path)
        
        # Initialize inference
        inference = AttendanceInference(
            model_path='models/face_recognizer.pkl',
            label_encoder_path='models/label_encoder.pkl',
            embeddings_path='models/embeddings.npy',
            labels_path='models/labels.npy'
        )
        
        # Detect faces
        detections = inference.detect_and_recognize(temp_path)
        
        # Clean up
        os.remove(temp_path)
        
        return jsonify({
            'faces_detected': len(detections),
            'detections': detections
        })
        
    except Exception as e:
        print(f"Error in test detection: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/attendance/live', methods=['GET'])
def get_live_attendance():
    """Get live attendance records"""
    session_id = request.args.get('session_id')
    limit = request.args.get('limit', 100)
    
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    
    cursor = conn.cursor(dictionary=True)
    
    if session_id:
        query = '''SELECT * FROM attendance_live 
                   WHERE session_id = %s 
                   ORDER BY timestamp DESC LIMIT %s'''
        cursor.execute(query, (session_id, limit))
    else:
        query = '''SELECT * FROM attendance_live 
                   ORDER BY timestamp DESC LIMIT %s'''
        cursor.execute(query, (limit,))
    
    records = cursor.fetchall()
    
    # Convert timestamps to ISO format for consistent parsing
    for record in records:
        if record.get('timestamp'):
            record['timestamp'] = record['timestamp'].isoformat()
    
    cursor.close()
    conn.close()
    
    return jsonify(records)

@app.route('/api/attendance/live/sessions', methods=['GET'])
def get_live_sessions():
    """Get list of live attendance sessions"""
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute('''
        SELECT DISTINCT session_id, class_name, 
               MIN(timestamp) as start_time,
               MAX(timestamp) as end_time,
               COUNT(*) as record_count
        FROM attendance_live
        GROUP BY session_id, class_name
        ORDER BY start_time DESC
    ''')
    sessions = cursor.fetchall()
    
    # Convert timestamps to ISO format for consistent parsing
    for session in sessions:
        if session.get('start_time'):
            session['start_time'] = session['start_time'].isoformat()
        if session.get('end_time'):
            session['end_time'] = session['end_time'].isoformat()
    
    cursor.close()
    conn.close()
    
    return jsonify(sessions)

@app.route('/api/attendance/live/current', methods=['GET'])
def get_current_live_attendance():
    """Get current live attendance (last 2 minutes for truly live updates)"""
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute('''
        SELECT student_name, 
               status, 
               MAX(confidence) as confidence, 
               MAX(timestamp) as timestamp, 
               session_id
        FROM attendance_live
        WHERE timestamp >= DATE_SUB(NOW(), INTERVAL 2 MINUTE)
        AND status = 'present'
        GROUP BY student_name, session_id
        ORDER BY timestamp DESC
    ''')
    records = cursor.fetchall()
    
    # Convert timestamps to ISO format for consistent parsing
    for record in records:
        if record['timestamp']:
            record['timestamp'] = record['timestamp'].isoformat()
    
    cursor.close()
    conn.close()
    
    return jsonify(records)

@app.route('/api/attendance/live/<int:record_id>', methods=['DELETE'])
def delete_live_attendance(record_id):
    """Delete a specific live attendance record"""
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    
    try:
        cursor = conn.cursor()
        cursor.execute('DELETE FROM attendance_live WHERE id = %s', (record_id,))
        conn.commit()
        
        if cursor.rowcount == 0:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Record not found'}), 404
        
        cursor.close()
        conn.close()
        return jsonify({'message': 'Record deleted successfully'}), 200
    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({'error': str(e)}), 500

@app.route('/api/attendance/live/session/<session_id>', methods=['DELETE'])
def delete_live_session(session_id):
    """Delete all records from a specific session"""
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    
    try:
        cursor = conn.cursor()
        cursor.execute('DELETE FROM attendance_live WHERE session_id = %s', (session_id,))
        deleted_count = cursor.rowcount
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({
            'message': f'Deleted {deleted_count} records from session',
            'deleted_count': deleted_count
        }), 200
    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # Disable reloader to prevent interruptions during processing
    app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)
