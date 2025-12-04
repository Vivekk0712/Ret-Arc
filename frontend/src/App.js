import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './App.css';
import UploadSection from './components/UploadSection';
import AttendanceView from './components/AttendanceView';
import StudentManagement from './components/StudentManagement';
import LiveAttendance from './components/LiveAttendance';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000/api';

function App() {
  const [activeTab, setActiveTab] = useState('upload');
  const [students, setStudents] = useState([]);
  const [theme, setTheme] = useState('dark');

  useEffect(() => {
    fetchStudents();
    // Load theme from localStorage
    const savedTheme = localStorage.getItem('theme') || 'dark';
    setTheme(savedTheme);
    document.body.className = savedTheme === 'light' ? 'light-mode' : '';
  }, []);

  const fetchStudents = async () => {
    try {
      const response = await axios.get(`${API_URL}/students`);
      setStudents(response.data);
    } catch (error) {
      console.error('Error fetching students:', error);
    }
  };

  const toggleTheme = () => {
    const newTheme = theme === 'dark' ? 'light' : 'dark';
    setTheme(newTheme);
    document.body.className = newTheme === 'light' ? 'light-mode' : '';
    localStorage.setItem('theme', newTheme);
  };

  return (
    <div className="App">
      <header className="header">
        <h1>🎓 Face Recognition Attendance System</h1>
        <button className="theme-toggle" onClick={toggleTheme} title="Toggle theme">
          <span className="theme-toggle-icon">
            {theme === 'dark' ? '☀️' : '🌙'}
          </span>
        </button>
      </header>

      <nav className="tabs">
        <button 
          className={activeTab === 'upload' ? 'active' : ''} 
          onClick={() => setActiveTab('upload')}
        >
          Upload Images
        </button>
        <button 
          className={activeTab === 'live' ? 'active' : ''} 
          onClick={() => setActiveTab('live')}
        >
          🔴 Live Attendance
        </button>
        <button 
          className={activeTab === 'attendance' ? 'active' : ''} 
          onClick={() => setActiveTab('attendance')}
        >
          View Attendance
        </button>
        <button 
          className={activeTab === 'students' ? 'active' : ''} 
          onClick={() => setActiveTab('students')}
        >
          Manage Students
        </button>
      </nav>

      <main className="content">
        {activeTab === 'upload' && <UploadSection apiUrl={API_URL} />}
        {activeTab === 'live' && <LiveAttendance apiUrl={API_URL} />}
        {activeTab === 'attendance' && <AttendanceView apiUrl={API_URL} />}
        {activeTab === 'students' && (
          <StudentManagement 
            apiUrl={API_URL} 
            students={students} 
            onUpdate={fetchStudents} 
          />
        )}
      </main>
    </div>
  );
}

export default App;
