import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './LiveAttendance.css';

function LiveAttendance({ apiUrl }) {
  const [currentAttendance, setCurrentAttendance] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [selectedSession, setSelectedSession] = useState(null);
  const [sessionDetails, setSessionDetails] = useState([]);
  const [loading, setLoading] = useState(false);
  const [autoRefresh, setAutoRefresh] = useState(true);

  // Fetch current live attendance
  const fetchCurrentAttendance = async () => {
    try {
      const response = await axios.get(`${apiUrl}/attendance/live/current`);
      const data = response.data;
      
      // Filter out records older than 2 minutes (backend already filters, but double-check)
      const now = new Date();
      const liveData = data.filter(record => {
        // Parse ISO timestamp from backend
        const recordTime = new Date(record.timestamp);
        
        // Check if date is valid
        if (isNaN(recordTime.getTime())) {
          console.warn('Invalid timestamp:', record.timestamp);
          return false;
        }
        
        const ageSeconds = (now - recordTime) / 1000;
        // Show records from last 2 minutes (120 seconds)
        return ageSeconds >= 0 && ageSeconds <= 120;
      });
      
      setCurrentAttendance(liveData);
    } catch (error) {
      console.error('Error fetching current attendance:', error);
      setCurrentAttendance([]); // Clear on error
    }
  };

  // Fetch sessions list
  const fetchSessions = async () => {
    try {
      const response = await axios.get(`${apiUrl}/attendance/live/sessions`);
      setSessions(response.data);
    } catch (error) {
      console.error('Error fetching sessions:', error);
    }
  };

  // Fetch session details
  const fetchSessionDetails = async (sessionId) => {
    setLoading(true);
    try {
      const response = await axios.get(`${apiUrl}/attendance/live?session_id=${sessionId}`);
      setSessionDetails(response.data);
    } catch (error) {
      console.error('Error fetching session details:', error);
    } finally {
      setLoading(false);
    }
  };

  // Delete a single record
  const deleteRecord = async (recordId) => {
    if (!window.confirm('Are you sure you want to delete this record?')) {
      return;
    }

    try {
      await axios.delete(`${apiUrl}/attendance/live/${recordId}`);
      // Refresh session details
      if (selectedSession) {
        fetchSessionDetails(selectedSession);
      }
      alert('Record deleted successfully');
    } catch (error) {
      console.error('Error deleting record:', error);
      alert('Failed to delete record');
    }
  };

  // Delete entire session
  const deleteSession = async (sessionId) => {
    if (!window.confirm('Are you sure you want to delete this entire session? This cannot be undone!')) {
      return;
    }

    try {
      await axios.delete(`${apiUrl}/attendance/live/session/${sessionId}`);
      // Refresh sessions list
      fetchSessions();
      // Clear selected session if it was deleted
      if (selectedSession === sessionId) {
        setSelectedSession(null);
        setSessionDetails([]);
      }
      alert('Session deleted successfully');
    } catch (error) {
      console.error('Error deleting session:', error);
      alert('Failed to delete session');
    }
  };

  // Auto-refresh effect
  useEffect(() => {
    fetchCurrentAttendance();
    fetchSessions();

    if (autoRefresh) {
      const interval = setInterval(() => {
        fetchCurrentAttendance();
        fetchSessions();
      }, 2000); // Refresh every 2 seconds for live feel

      return () => clearInterval(interval);
    }
  }, [autoRefresh]);

  // Fetch session details when selected
  useEffect(() => {
    if (selectedSession) {
      fetchSessionDetails(selectedSession);
    }
  }, [selectedSession]);

  const formatTimestamp = (timestamp) => {
    const date = new Date(timestamp);
    // Format: 12/4/2025, 12:52:14 AM (US format with correct date order)
    return date.toLocaleString('en-US', {
      month: 'numeric',
      day: 'numeric',
      year: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
      second: '2-digit',
      hour12: true
    });
  };

  const formatDuration = (start, end) => {
    const diff = new Date(end) - new Date(start);
    const minutes = Math.floor(diff / 60000);
    return `${minutes} min`;
  };

  return (
    <div className="live-attendance-container">
      {/* Current Live Status */}
      <div className="card">
        <div className="header-row">
          <h2>🔴 Live Now (Last 2 Minutes)</h2>
          <label className="auto-refresh-toggle">
            <input
              type="checkbox"
              checked={autoRefresh}
              onChange={(e) => setAutoRefresh(e.target.checked)}
            />
            Auto-refresh (2s)
          </label>
        </div>

        {currentAttendance.length === 0 ? (
          <div className="alert alert-info">
            <strong>No one detected in the last 2 minutes</strong>
            <br />
            <small>Attendance saves every 60 seconds. Stand in front of camera and wait for next save.</small>
          </div>
        ) : (
          <div className="live-grid">
            {currentAttendance.map((record, idx) => {
              const recordTime = new Date(record.timestamp);
              const now = new Date();
              const ageSeconds = Math.floor((now - recordTime) / 1000);
              
              // Validate age calculation and format nicely
              let displayAge = 'Just now';
              if (ageSeconds >= 0 && ageSeconds < 3600) {
                if (ageSeconds < 60) {
                  displayAge = `${ageSeconds}s ago`;
                } else {
                  const minutes = Math.floor(ageSeconds / 60);
                  displayAge = `${minutes}m ago`;
                }
              }
              
              return (
                <div key={idx} className="live-card live-pulse">
                  <div className="student-avatar-live">
                    {record.student_name.charAt(0).toUpperCase()}
                  </div>
                  <div className="student-info-live">
                    <h4>{record.student_name}</h4>
                    <p className="timestamp-small">
                      {displayAge}
                    </p>
                    {record.confidence && (
                      <p className="confidence-badge">
                        {(record.confidence * 100).toFixed(0)}%
                      </p>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Sessions History */}
      <div className="card">
        <h2>📊 Live Sessions History</h2>

        {sessions.length === 0 ? (
          <div className="alert alert-info">
            No live sessions recorded yet
            <br />
            <br />
            <strong>To start live attendance:</strong>
            <pre className="command-box">
              cd backend
              python live_attendance.py --class "Your Class Name"
            </pre>
          </div>
        ) : (
          <div className="sessions-list">
            {sessions.map((session) => (
              <div
                key={session.session_id}
                className={`session-card ${selectedSession === session.session_id ? 'active' : ''}`}
              >
                <div onClick={() => setSelectedSession(session.session_id)} style={{ cursor: 'pointer', flex: 1 }}>
                  <div className="session-header">
                    <h3>{session.class_name || 'Unknown Class'}</h3>
                    <span className="session-badge">
                      {session.record_count} records
                    </span>
                  </div>
                  <div className="session-details">
                    <p>
                      <strong>Session ID:</strong> {session.session_id}
                    </p>
                    <p>
                      <strong>Start:</strong> {formatTimestamp(session.start_time)}
                    </p>
                    <p>
                      <strong>Duration:</strong>{' '}
                      {formatDuration(session.start_time, session.end_time)}
                    </p>
                  </div>
                </div>
                <button
                  className="btn btn-danger btn-sm"
                  onClick={(e) => {
                    e.stopPropagation();
                    deleteSession(session.session_id);
                  }}
                  style={{ marginTop: '10px' }}
                >
                  🗑️ Delete Session
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Session Details */}
      {selectedSession && (
        <div className="card">
          <div className="header-row">
            <h2>📋 Session Details: {selectedSession}</h2>
            <button
              className="btn btn-secondary"
              onClick={() => setSelectedSession(null)}
            >
              Close
            </button>
          </div>

          {loading ? (
            <div className="loading">Loading session details...</div>
          ) : (
            <div className="table-container">
              <table className="attendance-table">
                <thead>
                  <tr>
                    <th>Student Name</th>
                    <th>Status</th>
                    <th>Confidence</th>
                    <th>Timestamp</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {sessionDetails.map((record) => (
                    <tr key={record.id}>
                      <td>{record.student_name}</td>
                      <td>
                        <span className={`status ${record.status}`}>
                          {record.status}
                        </span>
                      </td>
                      <td>
                        {record.confidence
                          ? `${(record.confidence * 100).toFixed(1)}%`
                          : '-'}
                      </td>
                      <td>{formatTimestamp(record.timestamp)}</td>
                      <td>
                        <button
                          className="btn btn-danger btn-sm"
                          onClick={() => deleteRecord(record.id)}
                          title="Delete this record"
                        >
                          🗑️
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default LiveAttendance;
