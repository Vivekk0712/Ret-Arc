@echo off
echo ========================================
echo  Attendance System - Mobile Access
echo ========================================
echo.

echo Finding your IP address...
echo.
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4 Address"') do (
    set IP=%%a
    set IP=!IP:~1!
    echo Your IP Address: !IP!
    echo.
    echo Access from mobile: http://!IP!:3000
    echo.
)

echo.
echo Starting servers...
echo.
echo [1/2] Starting Backend (Flask API)...
start "Backend API" cmd /k "cd backend && python app.py"
timeout /t 3 /nobreak >nul

echo [2/2] Starting Frontend (React)...
start "Frontend React" cmd /k "cd frontend && npm start"

echo.
echo ========================================
echo  Servers Starting...
echo ========================================
echo.
echo Backend:  http://localhost:5000
echo Frontend: http://localhost:3000
echo.
echo From mobile (same WiFi):
echo   http://YOUR_IP:3000
echo.
echo Press any key to open browser...
pause >nul

start http://localhost:3000

echo.
echo Servers are running in separate windows.
echo Close those windows to stop the servers.
echo.
pause
