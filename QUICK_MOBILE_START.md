# Quick Start - Mobile Access

## 🚀 Super Quick Setup (2 minutes)

### Step 1: Find Your IP Address
```bash
ipconfig
```
Look for "IPv4 Address" (e.g., `192.168.1.8`)

### Step 2: Start Servers

**Option A: Use Batch File (Windows)**
```bash
start_mobile_access.bat
```
This automatically starts everything!

**Option B: Manual Start**

Terminal 1:
```bash
cd backend
python app.py
```

Terminal 2:
```bash
cd frontend
npm start
```

### Step 3: Access from Phone

1. Connect phone to **same WiFi**
2. Open browser on phone
3. Go to: `http://YOUR_IP:3000`
   - Replace `YOUR_IP` with your computer's IP
   - Example: `http://192.168.1.8:3000`

## ✅ That's It!

You can now:
- Take attendance using phone camera
- View attendance records
- Manage students
- Everything works on mobile!

## 📱 Perfect For:

- Walking around classroom with phone
- Using phone's better camera
- Quick attendance marking
- Multiple angle captures

## 🔥 Pro Tip:

Use phone's rear camera for better quality photos!

## ❓ Not Working?

1. **Same WiFi?** Check both devices are on same network
2. **Firewall?** Allow ports 3000 and 5000
3. **Correct IP?** Double-check with `ipconfig`

See `MOBILE_ACCESS_GUIDE.md` for detailed troubleshooting.
