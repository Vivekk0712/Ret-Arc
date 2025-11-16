import React, { useState } from 'react';
import axios from 'axios';
import './UploadSection.css';

function UploadSection({ apiUrl }) {
  const [files, setFiles] = useState([]);
  const [className, setClassName] = useState('');
  const [date, setDate] = useState(new Date().toISOString().split('T')[0]);
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');

  const handleFileChange = (e) => {
    setFiles(Array.from(e.target.files));
    setError('');
  };

  const handleUpload = async () => {
    if (files.length === 0) {
      setError('Please select at least one image');
      return;
    }

    if (!className) {
      setError('Please enter class name');
      return;
    }

    setUploading(true);
    setError('');
    setResult(null);

    const formData = new FormData();
    files.forEach(file => {
      formData.append('files', file);
    });
    formData.append('class_name', className);
    formData.append('date', date);

    try {
      // Step 1: Upload images
      const uploadResponse = await axios.post(`${apiUrl}/upload`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      
      const jobId = uploadResponse.data.job_id;
      
      // Step 2: Process the uploaded images
      const processResponse = await axios.post(`${apiUrl}/process`, {
        job_id: jobId,
        class_name: className,
        date: date
      });
      
      setResult({
        ...uploadResponse.data,
        ...processResponse.data
      });
      setFiles([]);
    } catch (err) {
      setError(err.response?.data?.error || err.message || 'Upload/Processing failed');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="card">
      <h2>📸 Upload Classroom Images</h2>
      
      <div className="form-group">
        <label>Class Name</label>
        <input
          type="text"
          value={className}
          onChange={(e) => setClassName(e.target.value)}
          placeholder="e.g., CS101, Math-A"
        />
      </div>

      <div className="form-group">
        <label>Date</label>
        <input
          type="date"
          value={date}
          onChange={(e) => setDate(e.target.value)}
        />
      </div>

      <div className="form-group">
        <label>Select Images (Multiple angles recommended)</label>
        <input
          type="file"
          multiple
          accept="image/*"
          onChange={handleFileChange}
        />
        {files.length > 0 && (
          <p className="file-count">{files.length} file(s) selected</p>
        )}
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      
      {result && (
        <div className="alert alert-success">
          ✅ Processing complete!
          <br />Uploaded: {result.files_uploaded} images
          <br />Job ID: {result.job_id}
          
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginTop: '1rem' }}>
            {result.present && result.present.length > 0 && (
              <div>
                <strong style={{ color: '#155724' }}>✓ Present ({result.present.length}):</strong>
                <ul style={{ marginTop: '0.5rem', marginLeft: '1.5rem' }}>
                  {result.present.map((student, idx) => (
                    <li key={idx}>{student}</li>
                  ))}
                </ul>
              </div>
            )}
            
            {result.absent && result.absent.length > 0 && (
              <div>
                <strong style={{ color: '#721c24' }}>✗ Absent ({result.absent.length}):</strong>
                <ul style={{ marginTop: '0.5rem', marginLeft: '1.5rem' }}>
                  {result.absent.map((student, idx) => (
                    <li key={idx}>{student}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
          
          {result.present && result.present.length === 0 && (
            <>
              <br />
              <strong>⚠️ No students detected</strong>
            </>
          )}
        </div>
      )}

      <button
        className="btn btn-primary"
        onClick={handleUpload}
        disabled={uploading}
      >
        {uploading ? 'Uploading...' : '🚀 Upload & Process'}
      </button>

      <div className="info-box">
        <h3>ℹ️ Instructions</h3>
        <ul>
          <li>Upload 2-5 classroom images from different angles</li>
          <li>Ensure faces are clearly visible</li>
          <li>System will detect and recognize students automatically</li>
          <li>Results will be saved to attendance records</li>
        </ul>
      </div>
    </div>
  );
}

export default UploadSection;
