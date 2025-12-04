# Mobile Access Guide - Use App from Phone/Tablet

## Overview

Access your attendance system from any device on the same WiFi network (phone, tablet, another laptop).

## Setup (One-Time)

### Step 1: Find Your Computer's IP Address

**Windows:**
```bash
ipconfig
```
Look for "IPv4 Address" under your WiFi adapter (e.g., `192.168.1.8`)

**Mac/Linux:**
```bash
ifconfig
# or
ip addr show
```
Look for your local IP (e.g., `192.168.1.8`)

### Step 2: Configure Firewall (Windows)

Allow incoming connections on ports 3000 and 5000:

**Option A: Quick (Temporary)**
```bash
# Run as Administrator
netsh advfirewall firewall add rule name="React Dev Server" dir=in action=allow protocol=TCP localport=3000
netsh advfirewall firewall add rule name="Flask API" dir=in action=allow protocol=TCP localport=5000
```

**Option B: Windows Firewall GUI**
1. Open Windows Defender Firewall
2. Click "Advanced settings"
3. Click "Inbound Rules" → "New Rule"
4. Select "Port" → Next
5. Enter port `3000` → Next
6. Allow the connection → Next
7. Apply to all profiles → Next
8. Name it "React Dev Server" → Finish
9. Repeat for port `5000` (name it "Flask API")

### Step 3: Start Servers

**Backend (Flask API):**
```bash
cd backend
python app.py
```
Already configured to run on `0.0.0.0:5000` ✅

**Frontend (React):**
```bash
cd frontend
npm start
```
Now configured to run on `0.0.0.0:3000` ✅

## Access from Mobile

### Step 1: Connect to Same WiFi

Ensure your phone/tablet is on the **same WiFi network** as your computer.

### Step 2: Open Browser on Mobile

**Replace `192.168.1.8` with YOUR computer's IP address:**

```
http://192.168.1.8:3000
```

Example:
- If your IP is `192.168.1.100`, use: `http://192.168.1.100:3000`
- If your IP is `10.0.0.5`, use: `http://10.0.0.5:3000`

### Step 3: Use the App

Everything works on mobile:
- ✅ View attendance
- ✅ Manage students
- ✅ Upload images
- ✅ **Camera capture** (uses phone's camera!)
- ✅ Live attendance view

## Mobile Camera Feature

The camera capture feature works GREAT on mobile:
- Uses phone's rear camera (better quality)
- Walk around classroom taking photos
- Capture from multiple angles
- Upload directly from phone

Perfect for teachers! 📱

## Troubleshooting

### Can't connect from phone?

**1. Check same WiFi:**
```
Phone WiFi: MyWiFi-5G
Computer WiFi: MyWiFi-5G  ✅ Same network
```

**2. Verify IP address:**
```bash
# On computer, run:
ipconfig  # Windows
ifconfig  # Mac/Linux
```
Make sure you're using the correct IP.

**3. Check firewall:**
- Windows: Temporarily disable firewall to test
- If it works, add firewall rules (see Step 2 above)

**4. Test connection:**
```bash
# On phone browser, try:
http://YOUR_IP:5000/api/health

# Should show:
{"status":"ok","message":"Backend is running"}
```

**5. Check servers are running:**
```bash
# Backend should show:
Running on http://0.0.0.0:5000

# Frontend should show:
On Your Network:  http://192.168.1.8:3000
```

### Camera not working on phone?

**1. Use HTTPS (for camera access):**
Camera requires secure connection. Options:
- Use `localhost` on computer (works)
- Use local IP on same network (works on most browsers)
- For production, use HTTPS with SSL certificate

**2. Browser compatibility:**
- Chrome (Android): ✅ Works
- Safari (iOS): ✅ Works
- Firefox (Android): ✅ Works
- Samsung Internet: ✅ Works

**3. Grant camera permission:**
- Browser will ask for camera permission
- Click "Allow"
- Check browser settings if blocked

### Slow on mobile?

**1. Use WiFi (not mobile data):**
- Must be on same WiFi network
- Mobile data won't work (different network)

**2. Check WiFi signal:**
- Move closer to router
- Use 5GHz WiFi if available (faster)

**3. Optimize images:**
- Phone cameras are high-res (large files)
- App automatically compresses
- Upload 2-3 photos max for speed

## Advanced: Access from Anywhere (Internet)

### Option 1: ngrok (Easy, Free)

**Install ngrok:**
```bash
# Download from https://ngrok.com/download
# Or use chocolatey (Windows):
choco install ngrok

# Or npm:
npm install -g ngrok
```

**Expose backend:**
```bash
ngrok http 5000
```
You'll get a URL like: `https://abc123.ngrok.io`

**Expose frontend:**
```bash
ngrok http 3000
```
You'll get a URL like: `https://xyz789.ngrok.io`

**Update frontend API URL:**
Edit `frontend/src/App.js`:
```javascript
const apiUrl = 'https://abc123.ngrok.io/api';
```

Now access from anywhere:
```
https://xyz789.ngrok.io
```

### Option 2: Tailscale (Secure VPN)

1. Install Tailscale on computer and phone
2. Access using Tailscale IP
3. Secure and fast

### Option 3: Deploy to Cloud

Deploy to:
- Heroku (free tier)
- Vercel (frontend)
- Railway (backend)
- AWS/Azure/GCP

## Network Configuration Summary

| Service | Port | Bind Address | Access From |
|---------|------|--------------|-------------|
| **Backend** | 5000 | 0.0.0.0 | Any device on network |
| **Frontend** | 3000 | 0.0.0.0 | Any device on network |
| **MySQL** | 3306 | localhost | Computer only (secure) |

## Security Notes

### Local Network (Safe)
- Only accessible on your WiFi
- No internet exposure
- Safe for development/testing

### Production (If deploying)
- Use HTTPS (SSL certificate)
- Add authentication
- Secure database credentials
- Use environment variables
- Enable CORS properly
- Add rate limiting

## Quick Reference

### Start Everything (Windows)

**Terminal 1 - Backend:**
```bash
cd backend
python app.py
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm start
```

**Terminal 3 - Live Attendance (Optional):**
```bash
cd backend
python live_attendance.py --class "Class Name"
```

### Access URLs

**From Computer:**
- Frontend: `http://localhost:3000`
- Backend: `http://localhost:5000`

**From Phone (Same WiFi):**
- Frontend: `http://YOUR_IP:3000`
- Backend: `http://YOUR_IP:5000`

Replace `YOUR_IP` with your computer's IP address (e.g., `192.168.1.8`)

## Example: Teacher Use Case

**Scenario:** Teacher wants to take attendance using phone

1. **Setup (once):**
   - Start backend and frontend on classroom computer
   - Note computer's IP: `192.168.1.50`

2. **Daily use:**
   - Connect phone to classroom WiFi
   - Open: `http://192.168.1.50:3000`
   - Go to "Take Attendance"
   - Click "Open Camera"
   - Walk around classroom
   - Capture 3-4 photos from different angles
   - Click "Use These Photos"
   - Click "Upload & Process"
   - See results instantly!

**Time saved:** 5 minutes → 30 seconds! 🚀

## Benefits of Mobile Access

✅ **Flexibility:** Use any device
✅ **Convenience:** No need to transfer files
✅ **Better camera:** Phone cameras > laptop webcams
✅ **Mobility:** Walk around classroom
✅ **Multiple angles:** Easy to capture different views
✅ **Real-time:** Instant results
✅ **No installation:** Just open browser

Perfect for modern classrooms! 📱✨
