import React, { useState, useRef, useEffect } from 'react';
import axios from 'axios';
import './UploadSection.css';

function UploadSection({ apiUrl }) {
  const [files, setFiles] = useState([]);
  const [className, setClassName] = useState('');
  const [date, setDate] = useState(new Date().toISOString().split('T')[0]);
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  
  // Camera state
  const [cameraActive, setCameraActive] = useState(false);
  const [capturedPhotos, setCapturedPhotos] = useState([]);
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const streamRef = useRef(null);

  const handleFileChange = (e) => {
    setFiles(Array.from(e.target.files));
    setError('');
  };

  // Start camera
  const startCamera = async () => {
    try {
      console.log('Requesting camera access...');
      
      // Check if mediaDevices is supported
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        setError('Camera not supported in this browser. Try Chrome, Firefox, or Edge.');
        return;
      }

      const stream = await navigator.mediaDevices.getUserMedia({ 
        video: { 
          width: { ideal: 1280 },
          height: { ideal: 720 },
          facingMode: 'user'
        } 
      });
      
      console.log('Camera access granted!');
      
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        streamRef.current = stream;
        setCameraActive(true);
        setError('');
        console.log('Video stream connected');
      }
    } catch (err) {
      console.error('Camera error:', err);
      
      let errorMessage = 'Failed to access camera. ';
      
      if (err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError') {
        errorMessage += 'Permission denied. Please allow camera access in your browser settings.';
      } else if (err.name === 'NotFoundError' || err.name === 'DevicesNotFoundError') {
        errorMessage += 'No camera found. Please connect a webcam.';
      } else if (err.name === 'NotReadableError' || err.name === 'TrackStartError') {
        errorMessage += 'Camera is already in use by another application. Close other apps using the camera.';
      } else if (err.name === 'OverconstrainedError') {
        errorMessage += 'Camera does not support requested settings. Trying basic settings...';
        // Retry with basic settings
        try {
          const basicStream = await navigator.mediaDevices.getUserMedia({ video: true });
          if (videoRef.current) {
            videoRef.current.srcObject = basicStream;
            streamRef.current = basicStream;
            setCameraActive(true);
            setError('');
            return;
          }
        } catch (retryErr) {
          errorMessage += ' Retry failed.';
        }
      } else {
        errorMessage += err.message;
      }
      
      setError(errorMessage);
    }
  };

  // Stop camera
  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
      streamRef.current = null;
    }
    setCameraActive(false);
  };

  // Capture photo
  const capturePhoto = () => {
    if (videoRef.current && canvasRef.current) {
      const video = videoRef.current;
      const canvas = canvasRef.current;
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      
      const ctx = canvas.getContext('2d');
      ctx.drawImage(video, 0, 0);
      
      // Convert to blob
      canvas.toBlob((blob) => {
        const file = new File([blob], `capture_${Date.now()}.jpg`, { type: 'image/jpeg' });
        const url = URL.createObjectURL(blob);
        setCapturedPhotos(prev => [...prev, { file, url }]);
      }, 'image/jpeg', 0.9);
    }
  };

  // Remove captured photo
  const removePhoto = (index) => {
    setCapturedPhotos(prev => {
      const newPhotos = [...prev];
      URL.revokeObjectURL(newPhotos[index].url);
      newPhotos.splice(index, 1);
      return newPhotos;
    });
  };

  // Use captured photos for upload
  const useCapturedPhotos = () => {
    const photoFiles = capturedPhotos.map(photo => photo.file);
    setFiles(photoFiles);
    stopCamera();
    setCapturedPhotos([]);
  };

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      stopCamera();
      capturedPhotos.forEach(photo => URL.revokeObjectURL(photo.url));
    };
  }, []);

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
        
        <div style={{ display: 'flex', gap: '10px', marginBottom: '10px' }}>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={cameraActive ? stopCamera : startCamera}
            style={{ flex: 1 }}
          >
            {cameraActive ? '📷 Close Camera' : '📷 Open Camera'}
          </button>
          
          <label className="btn btn-secondary" style={{ flex: 1, margin: 0, textAlign: 'center', cursor: 'pointer' }}>
            📁 Choose Files
            <input
              type="file"
              multiple
              accept="image/*"
              onChange={handleFileChange}
              style={{ display: 'none' }}
            />
          </label>
        </div>

        {/* Camera View */}
        {cameraActive && (
          <div className="camera-container" style={{ 
            marginTop: '15px',
            border: '2px solid #4CAF50',
            borderRadius: '8px',
            padding: '10px',
            backgroundColor: '#f0f0f0'
          }}>
            <div style={{ 
              position: 'relative',
              backgroundColor: '#000',
              borderRadius: '8px',
              overflow: 'hidden'
            }}>
              <video
                ref={videoRef}
                autoPlay
                playsInline
                muted
                style={{
                  width: '100%',
                  maxHeight: '400px',
                  display: 'block'
                }}
              />
              <div style={{
                position: 'absolute',
                top: '10px',
                left: '10px',
                background: 'rgba(76, 175, 80, 0.9)',
                color: 'white',
                padding: '5px 10px',
                borderRadius: '4px',
                fontSize: '12px',
                fontWeight: 'bold'
              }}>
                🔴 LIVE
              </div>
            </div>
            <button
              type="button"
              className="btn btn-primary"
              onClick={capturePhoto}
              style={{ marginTop: '10px', width: '100%' }}
            >
              📸 Capture Photo ({capturedPhotos.length})
            </button>
          </div>
        )}

        {/* Captured Photos Preview */}
        {capturedPhotos.length > 0 && (
          <div style={{ marginTop: '15px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
              <strong>Captured: {capturedPhotos.length} photo(s)</strong>
              <button
                type="button"
                className="btn btn-success btn-sm"
                onClick={useCapturedPhotos}
              >
                ✓ Use These Photos
              </button>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(120px, 1fr))', gap: '10px' }}>
              {capturedPhotos.map((photo, idx) => (
                <div key={idx} style={{ position: 'relative' }}>
                  <img
                    src={photo.url}
                    alt={`Capture ${idx + 1}`}
                    style={{
                      width: '100%',
                      height: '100px',
                      objectFit: 'cover',
                      borderRadius: '4px',
                      border: '2px solid #4CAF50'
                    }}
                  />
                  <button
                    type="button"
                    onClick={() => removePhoto(idx)}
                    style={{
                      position: 'absolute',
                      top: '5px',
                      right: '5px',
                      background: 'rgba(255, 0, 0, 0.8)',
                      color: 'white',
                      border: 'none',
                      borderRadius: '50%',
                      width: '24px',
                      height: '24px',
                      cursor: 'pointer',
                      fontSize: '14px',
                      lineHeight: '1'
                    }}
                  >
                    ×
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Hidden canvas for photo capture */}
        <canvas ref={canvasRef} style={{ display: 'none' }} />

        {files.length > 0 && (
          <p className="file-count" style={{ marginTop: '10px' }}>
            ✓ {files.length} file(s) ready to upload
          </p>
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
          <li><strong>Camera Mode:</strong> Click "Open Camera" → Capture 2-5 photos from different angles → Click "Use These Photos"</li>
          <li><strong>File Mode:</strong> Click "Choose Files" → Select multiple images from your device</li>
          <li>Ensure faces are clearly visible in all photos</li>
          <li>System will detect and recognize students automatically</li>
          <li>Results will be saved to attendance records</li>
        </ul>
      </div>
    </div>
  );
}

export default UploadSection;
