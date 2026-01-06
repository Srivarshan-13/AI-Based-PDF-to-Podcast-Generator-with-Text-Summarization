# How to Run This Project - Complete Guide

## Prerequisites

### 1. Install Python 3.10 or higher

**Windows:**
1. Download Python from: https://www.python.org/downloads/
2. **IMPORTANT:** During installation, check ✅ "Add Python to PATH"
3. Click "Install Now"
4. After installation, open a **NEW** PowerShell window and verify:
   ```powershell
   python --version
   pip --version
   ```

## Setup Steps

### Step 1: Navigate to Project Directory

Open PowerShell and navigate to the project:
```powershell
cd "E:\project front"
```

### Step 2: Create Virtual Environment

```powershell
python -m venv venv
```

### Step 3: Activate Virtual Environment

**PowerShell:**
```powershell
.\venv\Scripts\Activate.ps1
```

If you get an execution policy error, run this first:
```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

**Alternative (if activation doesn't work):**
You can skip activation and use the venv Python directly:
```powershell
# Use venv\Scripts\python.exe directly instead of activating
```

### Step 4: Upgrade pip

```powershell
python -m pip install --upgrade pip
```

### Step 5: Install Dependencies

```powershell
pip install -r requirements.txt
```

This will install:
- Flask (web framework)
- Flask-Cors (CORS support)
- pypdf (PDF text extraction)
- google-generativeai (AI summarization)
- pyttsx3 (text-to-speech)
- python-dotenv (environment variables)
- gunicorn (production server)

### Step 6: Set Up API Key (Optional but Recommended)

Create a `.env` file in the project root:

**Option A: Using PowerShell**
```powershell
@"
GEMINI_API_KEY=your_api_key_here
FLASK_ENV=development
PORT=5000
"@ | Out-File -FilePath .env -Encoding utf8
```

**Option B: Manual Creation**
1. Create a new file named `.env` (with the dot at the start)
2. Add this content:
   ```
   GEMINI_API_KEY=your_api_key_here
   FLASK_ENV=development
   PORT=5000
   ```

**Get your API key:**
- Visit: https://makersuite.google.com/app/apikey
- Create a new API key
- Copy it and replace `your_api_key_here` in the `.env` file

**Note:** The project will work without an API key, but will use a basic (non-AI) summary fallback.

## Running the Project

### Method 1: Using the Startup Script (Recommended)

```powershell
python start_server.py
```

### Method 2: Run Server Directly

```powershell
python server.py
```

### Method 3: Using Flask Command

```powershell
flask run
```

## Access the Application

Once the server starts, you'll see:
```
[STARTUP] Starting PDF to Podcast Generator...
[INFO] Server will be available at: http://127.0.0.1:5000
```

**Open your browser and go to:**
- Main app: http://127.0.0.1:5000
- Health check: http://127.0.0.1:5000/healthz

## Using the Application

1. **Upload PDF**: Click or drag & drop a PDF file (max 50MB)
2. **Process**: Click "Process PDF" button
3. **Wait**: The app will:
   - Extract text from PDF
   - Generate AI summary (if API key is set)
   - Convert summary to audio podcast
4. **Listen**: Play the generated audio
5. **Download**: Save the audio file to your device

## Troubleshooting

### Python Not Found
- Make sure Python is installed and added to PATH
- Restart PowerShell after installing Python
- Try using `py` instead of `python`:
  ```powershell
  py -m venv venv
  py start_server.py
  ```

### Module Not Found Errors
- Make sure virtual environment is activated
- Reinstall dependencies: `pip install -r requirements.txt`

### Port Already in Use
- Change the port in `start_server.py` or `server.py`
- Or stop the process using port 5000

### API Key Issues
- Check `.env` file exists and has correct format
- Verify API key is valid at https://makersuite.google.com/app/apikey
- Check server logs for specific error messages

### TTS (Text-to-Speech) Issues
- Windows should have built-in TTS voices
- If audio generation fails, the app will create a fallback silent audio file

## Stopping the Server

Press `Ctrl + C` in the terminal to stop the server.

## Production Deployment

For production, use Gunicorn:
```powershell
gunicorn app:app --config gunicorn.conf.py
```

Or use Docker (see Dockerfile in project root).

