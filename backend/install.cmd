@echo off
echo Installing backend dependencies...
echo.

echo Step 1: Upgrading pip and setuptools...
python -m pip install --upgrade pip setuptools wheel
echo.

echo Step 2: Installing core dependencies...
pip install Flask==3.0.0
pip install flask-cors==4.0.0
pip install mysql-connector-python==9.1.0
pip install opencv-python==4.10.0.84
pip install numpy==1.26.4
pip install scikit-learn==1.5.2
pip install python-dotenv==1.0.0
pip install Pillow==10.4.0
pip install albumentations==1.4.0
pip install onnxruntime==1.19.2
echo.

echo Step 3: Installing InsightFace...
echo Trying method 1: Direct install with no-build-isolation...
pip install insightface --no-build-isolation
if %errorlevel% neq 0 (
    echo Method 1 failed. Trying method 2: Standard install...
    pip install insightface
)
echo.

echo Installation complete!
echo.
echo To verify, run: python -c "from insightface.app import FaceAnalysis; print('Success!')"
pause
