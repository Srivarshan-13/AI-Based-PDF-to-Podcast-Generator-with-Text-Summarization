# Quick Start Guide

## 🚀 Run the Project (Easiest Way)

### Windows:
1. **Double-click `run.bat`** - This will automatically:
   - Create virtual environment (if needed)
   - Install all dependencies
   - Start the server

2. **Or use PowerShell:**
   ```powershell
   .\run.ps1
   ```

### Manual Setup (if scripts don't work):

```powershell
# 1. Create virtual environment
python -m venv venv

# 2. Activate it
.\venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the server
python start_server.py
```

## 🌐 Access the Application

Once the server starts, open your browser and go to:
- **Main App:** http://127.0.0.1:5000
- **Health Check:** http://127.0.0.1:5000/healthz

## 📝 Features

✨ **New Features:**
- 🎨 Beautiful gradient color scheme with animated backgrounds
- ✨ Modern glassmorphism effects
- 🎵 **2+ minute audio duration** - Extended summaries ensure longer podcasts
- 🌈 Smooth animations and transitions
- 📱 Fully responsive design

## 🔑 API Key (Optional)

The app works without an API key but will use basic summaries. For AI-powered summaries:

1. Get your API key from: https://makersuite.google.com/app/apikey
2. Create a `.env` file in the project root:
   ```
   GEMINI_API_KEY=your_api_key_here
   ```

## 📦 Requirements

- Python 3.10 or higher
- All dependencies are in `requirements.txt` (auto-installed by run scripts)

## 🛑 Stopping the Server

Press `Ctrl + C` in the terminal

## 🐛 Troubleshooting

- **Python not found:** Install Python from https://www.python.org/downloads/ (check "Add to PATH")
- **Port in use:** Change port in `start_server.py` or `server.py`
- **Module errors:** Make sure venv is activated and dependencies are installed


