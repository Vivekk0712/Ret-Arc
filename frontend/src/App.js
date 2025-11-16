import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './App.css';
import UploadSection from './components/UploadSection';
import AttendanceView from './components/AttendanceView';
import StudentManagement from './components/StudentManagement';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000/api';

function App() {
  const [activeTab, setActiveTab] = useState('upload');
  const [students, setStudents] = useState([]);

  useEffect(() => {
    fetchStudents();
  }, []);

  const fetchStudents = async () => {
    try {
      const response = await axios.get(`${API_URL}/students`);
      setStudents(response.data);
    } catch (error) {
      console.error('Error fetching students:', error);
    }
  };

  return (
    <div className="App">
      <header className="header">
        <h1>🎓 Face Recognition Attendance System</h1>
      </header>

      <nav className="tabs">
        <button 
          className={activeTab === 'upload' ? 'active' : ''} 
          onClick={() => setActiveTab('upload')}
        >
          Upload Images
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
