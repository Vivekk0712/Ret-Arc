import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './AttendanceView.css';

function AttendanceView({ apiUrl }) {
  const [records, setRecords] = useState([]);
  const [filterDate, setFilterDate] = useState('');
  const [filterClass, setFilterClass] = useState('');
  const [loading, setLoading] = useState(false);
  const [deleting, setDeleting] = useState(null);

  useEffect(() => {
    fetchAttendance();
  }, []);

  const fetchAttendance = async () => {
    setLoading(true);
    try {
      const params = {};
      if (filterDate) params.date = filterDate;
      if (filterClass) params.class_name = filterClass;

      const response = await axios.get(`${apiUrl}/attendance`, { params });
      setRecords(response.data);
    } catch (error) {
      console.error('Error fetching attendance:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleFilter = () => {
    fetchAttendance();
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Are you sure you want to delete this attendance record?')) {
      return;
    }

    setDeleting(id);
    try {
      await axios.delete(`${apiUrl}/attendance/${id}`);
      setRecords(records.filter(record => record.id !== id));
    } catch (error) {
      console.error('Error deleting attendance:', error);
      alert('Failed to delete attendance record');
    } finally {
      setDeleting(null);
    }
  };

  const handleDeleteAll = async () => {
    if (records.length === 0) {
      alert('No attendance records to delete');
      return;
    }

    if (!window.confirm(`⚠️ DELETE ALL ATTENDANCE RECORDS?\n\nThis will permanently delete all ${records.length} attendance records.\n\nTHIS CANNOT BE UNDONE!\n\nClick OK to confirm.`)) {
      return;
    }

    setDeleting('all');
    try {
      const response = await axios.delete(`${apiUrl}/attendance/delete-all`);
      alert(response.data.message);
      setRecords([]);
      fetchAttendance();
    } catch (error) {
      console.error('Error deleting all attendance:', error);
      alert('Failed to delete all attendance records');
    } finally {
      setDeleting(null);
    }
  };

  return (
    <div className="card">
      <div className="header-row">
        <h2>📊 Attendance Records</h2>
        {records.length > 0 && (
          <button
            className="btn btn-danger"
            onClick={handleDeleteAll}
            disabled={deleting === 'all'}
          >
            {deleting === 'all' ? 'Deleting...' : '🗑️ Delete All'}
          </button>
        )}
      </div>

      <div className="filters">
        <div className="form-group">
          <label>Filter by Date</label>
          <input
            type="date"
            value={filterDate}
            onChange={(e) => setFilterDate(e.target.value)}
          />
        </div>

        <div className="form-group">
          <label>Filter by Class</label>
          <input
            type="text"
            value={filterClass}
            onChange={(e) => setFilterClass(e.target.value)}
            placeholder="e.g., CS101"
          />
        </div>

        <button className="btn btn-primary" onClick={handleFilter}>
          🔍 Filter
        </button>
      </div>

      {loading ? (
        <div className="loading">Loading...</div>
      ) : records.length === 0 ? (
        <div className="alert alert-info">No attendance records found</div>
      ) : (
        <>
          <div className="stats-grid">
            <div className="stat-card present-card">
              <div className="stat-number">
                {records.filter(r => r.status === 'present').length}
              </div>
              <div className="stat-label">Present</div>
            </div>
            <div className="stat-card absent-card">
              <div className="stat-number">
                {records.filter(r => r.status === 'absent').length}
              </div>
              <div className="stat-label">Absent</div>
            </div>
            <div className="stat-card total-card">
              <div className="stat-number">{records.length}</div>
              <div className="stat-label">Total Records</div>
            </div>
          </div>
        </>
      )}
      
      {!loading && records.length > 0 && (
        <div className="table-container">
          <table className="attendance-table">
            <thead>
              <tr>
                <th>Date</th>
                <th>Student ID</th>
                <th>Name</th>
                <th>Class</th>
                <th>Status</th>
                <th>Confidence</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {records.map((record) => (
                <tr key={record.id}>
                  <td>{record.date}</td>
                  <td>{record.student_id}</td>
                  <td>{record.name}</td>
                  <td>{record.class_name}</td>
                  <td>
                    <span className={`status ${record.status}`}>
                      {record.status}
                    </span>
                  </td>
                  <td>{record.confidence ? `${(record.confidence * 100).toFixed(1)}%` : '-'}</td>
                  <td>
                    <button
                      className="btn-delete"
                      onClick={() => handleDelete(record.id)}
                      disabled={deleting === record.id}
                    >
                      {deleting === record.id ? '...' : '🗑️'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export default AttendanceView;
