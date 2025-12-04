import React, { useState } from 'react';
import axios from 'axios';
import './StudentManagement.css';

function StudentManagement({ apiUrl, students, onUpdate }) {
  const [showForm, setShowForm] = useState(false);
  const [studentId, setStudentId] = useState('');
  const [name, setName] = useState('');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [deleting, setDeleting] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');

    if (!studentId || !name) {
      setError('Both fields are required');
      return;
    }

    try {
      await axios.post(`${apiUrl}/students`, {
        student_id: studentId,
        name: name
      });
      setSuccess('Student added successfully!');
      setStudentId('');
      setName('');
      setShowForm(false);
      onUpdate();
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to add student');
    }
  };

  const handleDelete = async (id, studentName) => {
    if (!window.confirm(`Are you sure you want to delete ${studentName}?\n\nThis will also delete:\n- All attendance records\n- All embeddings\n\nThis action cannot be undone!`)) {
      return;
    }

    setDeleting(id);
    setError('');
    setSuccess('');

    try {
      await axios.delete(`${apiUrl}/students/${id}`);
      setSuccess(`${studentName} deleted successfully!`);
      onUpdate();
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to delete student');
    } finally {
      setDeleting(null);
    }
  };

  return (
    <div className="card">
      <div className="header-row">
        <h2>👥 Student Management</h2>
        <button
          className="btn btn-primary"
          onClick={() => setShowForm(!showForm)}
        >
          {showForm ? 'Cancel' : '+ Add Student'}
        </button>
      </div>

      {showForm && (
        <form onSubmit={handleSubmit} className="student-form">
          <div className="form-group">
            <label>Student ID</label>
            <input
              type="text"
              value={studentId}
              onChange={(e) => setStudentId(e.target.value)}
              placeholder="e.g., S12345"
            />
          </div>

          <div className="form-group">
            <label>Full Name</label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g., John Doe"
            />
          </div>

          {error && <div className="alert alert-error">{error}</div>}
          {success && <div className="alert alert-success">{success}</div>}

          <button type="submit" className="btn btn-primary">
            Save Student
          </button>
        </form>
      )}

      <div className="students-list">
        <h3>Registered Students ({students.length})</h3>
        {students.length === 0 ? (
          <div className="alert alert-info">No students registered yet</div>
        ) : (
          <div className="student-grid">
            {students.map((student) => (
              <div key={student.id} className="student-card">
                <div className="student-avatar">
                  {student.name.charAt(0).toUpperCase()}
                </div>
                <div className="student-info">
                  <h4>{student.name}</h4>
                  <p>{student.student_id}</p>
                </div>
                <button
                  className="btn-delete-student"
                  onClick={() => handleDelete(student.id, student.name)}
                  disabled={deleting === student.id}
                  title="Delete student"
                >
                  {deleting === student.id ? '...' : '🗑️'}
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default StudentManagement;
