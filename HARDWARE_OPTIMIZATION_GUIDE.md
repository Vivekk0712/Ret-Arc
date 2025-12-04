# Hardware Optimization Guide - Auto-Detection

## Overview

The system now **automatically detects your hardware** and optimizes performance settings accordingly. No manual configuration needed!

## Supported Hardware

### 1. NVIDIA GPU (CUDA)
**Auto-detected:** NVIDIA graphics card with CUDA support
**Settings:**
- `ctx_id = 0` (GPU mode)
- `det_size = (640, 640)` (High quality)
- `process_interval = 3` (Process every 3rd frame = 10 FPS)
- **Performance:** Ultra smooth, 30 FPS display, 10 FPS face detection

### 2. Apple Silicon (M1/M2/M3)
**Auto-detected:** MacBook with M1, M2, or M3 chip
**Settings:**
- `ctx_id = 0` (GPU mode)
- `det_size = (512, 512)` (Balanced quality)
- `process_interval = 2` (Process every 2nd frame = 15 FPS)
- **Performance:** Buttery smooth, 30 FPS display, 15 FPS face detection

### 3. CPU Only (Intel/AMD)
**Auto-detected:** No GPU available
**Settings:**
- `ctx_id = -1` (CPU mode)
- `det_size = (256, 256)` (Optimized for speed)
- `process_interval = 10` (Process every 10th frame = 3 FPS)
- **Performance:** Smooth display, 30 FPS display, 3 FPS face detection

## How It Works

### Detection Logic

```python
# Check for GPU availability
import torch
has_cuda = torch.cuda.is_available()  # NVIDIA GPU
has_mps = torch.backends.mps.is_available()  # Apple Silicon

# Check system info
import platform
system = platform.system()  # Darwin = macOS
machine = platform.machine()  # arm64 = Apple Silicon
```

### Optimization Strategy

1. **Display FPS:** Always 30 FPS (smooth video)
2. **Processing FPS:** Varies by hardware
   - GPU: 10-15 FPS (high quality detection)
   - CPU: 3 FPS (efficient detection)
3. **Frame Caching:** Reuses processed frames between detections
4. **Adaptive Rendering:** Only processes what's needed

## Performance Comparison

| Hardware | Display FPS | Detection FPS | Quality | Lag |
|----------|-------------|---------------|---------|-----|
| **MacBook M3** | 30 | 15 | High | None |
| **NVIDIA RTX** | 30 | 10 | Ultra | None |
| **Intel i5 (CPU)** | 30 | 3 | Good | None |
| **Old Laptop** | 30 | 3 | Good | Minimal |

## What You'll See on Startup

### MacBook M3 Example:
```
🔄 Loading face recognition model...
✅ Apple Silicon detected - High performance mode
   • Detection size: (512, 512)
   • Processing: Every 2 frames
   • Context ID: 0 (GPU)
✅ Model loaded successfully
```

### NVIDIA GPU Example:
```
🔄 Loading face recognition model...
✅ NVIDIA GPU detected - Ultra performance mode
   • Detection size: (640, 640)
   • Processing: Every 3 frames
   • Context ID: 0 (GPU)
✅ Model loaded successfully
```

### CPU Only Example:
```
🔄 Loading face recognition model...
✅ CPU mode - Optimized for efficiency
   • Detection size: (256, 256)
   • Processing: Every 10 frames
   • Context ID: -1 (CPU)
✅ Model loaded successfully
```

## Manual Override (Advanced)

If you want to force specific settings, edit `backend/live_attendance.py`:

```python
# Force GPU mode (MacBook M3)
ctx_id = 0
det_size = (512, 512)
process_interval = 2

# Force high-end GPU mode
ctx_id = 0
det_size = (640, 640)
process_interval = 3

# Force CPU mode (testing)
ctx_id = -1
det_size = (256, 256)
process_interval = 10
```

## Troubleshooting

### "Apple Silicon detected" but still slow?
- Make sure PyTorch is installed with MPS support:
  ```bash
  pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
  ```

### "NVIDIA GPU detected" but using CPU?
- Install CUDA-enabled PyTorch:
  ```bash
  pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
  ```

### Video still laggy?
1. Close other applications
2. Check camera resolution (should auto-set to 640x480)
3. Reduce `det_size` manually if needed
4. Increase `process_interval` (process fewer frames)

## FPS Display

The system now shows real-time FPS in the info panel:
- **Display FPS:** How fast frames are shown (should be ~30)
- **Processing FPS:** How often faces are detected (varies by hardware)

## Key Improvements

1. **Zero Configuration:** Works out of the box on any hardware
2. **Optimal Performance:** Automatically uses best settings for your system
3. **Smooth Video:** 30 FPS display regardless of processing speed
4. **Frame Caching:** Reuses processed frames for butter-smooth experience
5. **Real-time Feedback:** Shows FPS and performance metrics

## Testing Your Setup

Run the live attendance system:
```bash
cd backend
python live_attendance.py --class "Test"
```

Watch the startup messages to see what was detected. The FPS counter in the top-right will show your actual performance.

**Expected FPS:**
- MacBook M3: 28-30 FPS
- NVIDIA GPU: 28-30 FPS  
- CPU Only: 28-30 FPS (display), 3 FPS (detection)

All configurations should feel smooth and responsive!
