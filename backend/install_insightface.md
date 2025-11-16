# Installing InsightFace on Python 3.12

InsightFace has compatibility issues with Python 3.12. Here are the solutions:

## Option 1: Install from GitHub (Recommended)

```cmd
pip install git+https://github.com/deepinsight/insightface.git@master
```

## Option 2: Use Python 3.11 or 3.10

If the above doesn't work, downgrade Python:

1. Uninstall Python 3.12
2. Install Python 3.11 from https://www.python.org/downloads/
3. Recreate virtual environment:
   ```cmd
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   pip install insightface
   ```

## Option 3: Install with setuptools workaround

```cmd
pip install setuptools
pip install insightface --no-build-isolation
```

## Verify Installation

```cmd
python -c "from insightface.app import FaceAnalysis; print('Success!')"
```
