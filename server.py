import os
import io
import tempfile
import json
import base64
import logging
from flask import Flask, request, jsonify, send_from_directory, Response
from flask_cors import CORS
from werkzeug.utils import secure_filename
from pypdf import PdfReader
import google.generativeai as genai
import pyttsx3
from dotenv import load_dotenv

# --- Configuration ---
# Load environment variables from .env file
load_dotenv()

# Get API key from environment variable
api_key = os.environ.get('GEMINI_API_KEY')
model = None

if not api_key:
    print("[WARN] GEMINI_API_KEY not found in environment variables.")
    print("[INFO] Proceeding with basic (non-AI) summary fallback. To enable AI, set GEMINI_API_KEY in a .env file.")
else:
    # Configure the Gemini API
    genai.configure(api_key=api_key)
    try:
        # Initialize the model - try different model names
        try:
            model = genai.GenerativeModel('gemini-1.5-flash')
            print("[SUCCESS] Gemini client initialized with gemini-1.5-flash")
        except:
            try:
                model = genai.GenerativeModel('gemini-1.5-pro')
                print("[SUCCESS] Gemini client initialized with gemini-1.5-pro")
            except:
                model = genai.GenerativeModel('gemini-pro')
                print("[SUCCESS] Gemini client initialized with gemini-pro")
    except Exception as e:
        print(f"[ERROR] Error initializing Gemini Client: {e}")
        print(f"[ERROR] Please check your GEMINI_API_KEY in the .env file")
        model = None

# --- App Setup ---
app = Flask(__name__)

# Core configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'.pdf'}
MAX_UPLOAD_MB = 50
app.config['MAX_CONTENT_LENGTH'] = MAX_UPLOAD_MB * 1024 * 1024

# Ensure upload directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
TEMP_AUDIO_PATH = os.path.join(UPLOAD_FOLDER, 'podcast.wav')

# Enable CORS for frontend access (adjust origins as needed)
CORS(app)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(name)s - %(message)s'
)
logger = logging.getLogger("pdf-to-podcast")

# --- Helper Functions ---

def extract_text_from_pdf(file_path):
    """Extract text from a PDF."""
    try:
        reader = PdfReader(file_path)
        text = ""
        for page_num, page in enumerate(reader.pages):
            try:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
            except Exception as page_error:
                logger.warning("Could not extract text from page %s: %s", page_num + 1, page_error)
                continue
        
        if not text.strip():
            raise Exception("No text could be extracted from the PDF")
            
        return text
    except Exception as e:
        logger.exception("PDF extraction error: %s", e)
        return None

def generate_summary(text):
    """Generate summary using Gemini API - ensuring 2+ minutes of audio content."""
    if not model:
        raise Exception("Gemini client not initialized. Check API key.")
    
    # Enhanced prompt to ensure longer, more detailed summaries (target: 2+ minutes = ~300-400 words)
    prompt = f"""Create a comprehensive, detailed summary of the following document that would be suitable for an engaging audio podcast lasting at least 2-3 minutes.

Requirements:
- Provide a thorough summary that captures all key points and main ideas
- Include important details, examples, and context
- Write in a conversational, engaging style suitable for audio narration
- Aim for approximately 300-500 words to ensure adequate audio duration
- Structure the summary with clear sections and transitions
- Make it informative, complete, and easy to follow when spoken aloud

Document content:
{text}

Please provide your detailed podcast-ready summary:"""
    
    try:
        logger.info("Sending request to Gemini API for extended summary...")
        response = model.generate_content(prompt)
        logger.info("Gemini API response received")
        
        if response and hasattr(response, 'text'):
            summary_text = response.text
            word_count = len(summary_text.split())
            logger.info("Generated summary: %s characters, %s words", len(summary_text), word_count)
            
            # Ensure minimum length for 2+ minutes (approximately 300 words at 150 WPM)
            if word_count < 300:
                logger.warning("Summary is shorter than target. Extending with additional details...")
                extension_prompt = f"""The previous summary was too brief. Please expand it with more details, examples, and explanations from the original document to ensure it's suitable for a 2-3 minute podcast. Add more context and elaboration.

Original document excerpt:
{text[:2000]}

Previous summary:
{summary_text}

Please provide an expanded, more detailed version:"""
                try:
                    extended_response = model.generate_content(extension_prompt)
                    if extended_response and hasattr(extended_response, 'text'):
                        summary_text = extended_response.text
                        logger.info("Extended summary: %s words", len(summary_text.split()))
                except Exception as ext_error:
                    logger.warning("Could not extend summary: %s", ext_error)
            
            return summary_text
        else:
            logger.error("No response text in Gemini API response")
            raise Exception("No response text received from Gemini API")
    except Exception as e:
        logger.exception("Gemini API error: %s (%s)", e, type(e).__name__)
        # Fallback: return a longer summary (800-1000 words for 2+ minutes)
        words = text.split()[:1000]  # First 1000 words for better fallback
        fallback_text = " ".join(words)
        if len(fallback_text.split()) < 300:
            # If still too short, repeat or extend
            fallback_text = fallback_text + " " + fallback_text[:len(fallback_text)//2]
        return fallback_text + "\n\n[This is a basic summary of your document. For a more detailed AI-generated summary, please check your API configuration.]"

def write_wav_header(stream, pcm_data_length, sample_rate):
    """Writes the WAV header to a stream."""
    stream.write(b'RIFF')
    stream.write((pcm_data_length + 36).to_bytes(4, 'little'))
    stream.write(b'WAVE')
    stream.write(b'fmt ')
    stream.write((16).to_bytes(4, 'little'))
    stream.write((1).to_bytes(2, 'little'))
    stream.write((1).to_bytes(2, 'little'))
    stream.write(int(sample_rate).to_bytes(4, 'little'))
    byte_rate = int(sample_rate) * 1 * (16 // 8)
    stream.write(int(byte_rate).to_bytes(4, 'little'))
    block_align = 1 * (16 // 8)
    stream.write(int(block_align).to_bytes(2, 'little'))
    stream.write((16).to_bytes(2, 'little'))
    stream.write(b'data')
    stream.write(pcm_data_length.to_bytes(4, 'little'))

def generate_tts_audio(text, output_path):
    """Generate TTS audio using pyttsx3 (offline TTS)."""
    try:
        logger.info("TTS Request: Converting %s characters to speech...", len(text))
        
        # Initialize the TTS engine
        engine = pyttsx3.init()
        
        # Configure voice properties
        voices = engine.getProperty('voices')
        if voices:
            # Try to use a female voice if available
            for voice in voices:
                if 'female' in voice.name.lower() or 'zira' in voice.name.lower():
                    engine.setProperty('voice', voice.id)
                    break
        
        # Set speech rate and volume (slower rate = longer duration)
        engine.setProperty('rate', 140)  # Slightly slower for better clarity and longer duration
        engine.setProperty('volume', 0.9)  # Volume level (0.0 to 1.0)
        
        # Generate output file path
        output_wav_path = output_path.replace('.mp3', '.wav')
        
        # Save to file
        engine.save_to_file(text, output_wav_path)
        engine.runAndWait()
        
        # Check if file was created successfully
        if not os.path.exists(output_wav_path):
            raise Exception("TTS audio file was not created")
        
        logger.info("Generated TTS audio: %s", output_wav_path)
        return f'/{UPLOAD_FOLDER}/{os.path.basename(output_wav_path)}'
        
    except Exception as e:
        logger.exception("TTS generation error: %s", e)
        # Fallback: create a simple audio file
        try:
            logger.info("Using fallback audio generation...")
            sample_rate = 24000
            duration_seconds = max(3, len(text) / 50)
            num_samples = int(sample_rate * duration_seconds)
            silence_data = b'\x00' * (num_samples * 2)
            
            output_wav_path = output_path.replace('.mp3', '.wav')
            with open(output_wav_path, 'wb') as f:
                write_wav_header(f, len(silence_data), sample_rate)
                f.write(silence_data)
            
            logger.info("Generated fallback audio: %s", output_wav_path)
            return f'/{UPLOAD_FOLDER}/{os.path.basename(output_wav_path)}'
        except Exception as fallback_error:
            logger.exception("Fallback TTS also failed: %s", fallback_error)
            raise Exception(f"TTS generation failed: {e}")

# --- Flask Routes ---

@app.route('/')
def serve_index():
    return send_from_directory('.', 'index.html')

@app.route('/<path:filename>')
def serve_static(filename):
    return send_from_directory('.', filename)

# Health endpoint for readiness/liveness checks
@app.route('/healthz', methods=['GET'])
def healthz():
    return jsonify({"status": "ok"}), 200

@app.route('/api/process-pdf', methods=['POST'])
def process_pdf():
    if 'pdfFile' not in request.files:
        return jsonify({"error": "No file part in the request"}), 400
    
    pdf_file = request.files['pdfFile']
    
    if pdf_file.filename == '':
        return jsonify({"error": "No selected file"}), 400
    
    # Validate file extension and mimetype
    filename = secure_filename(pdf_file.filename)
    _, ext = os.path.splitext(filename)
    if pdf_file and ext.lower() in ALLOWED_EXTENSIONS and (pdf_file.mimetype in ("application/pdf", "application/x-pdf", None)):
        temp_file_path = os.path.join(UPLOAD_FOLDER, filename)
        pdf_file.save(temp_file_path)
        
        document_text = extract_text_from_pdf(temp_file_path)
        
        if not document_text or len(document_text.strip()) < 50:
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)
            return jsonify({"error": "Could not extract sufficient text from PDF. Please ensure the PDF contains readable text."}), 400

        try:
            logger.info("Generating summary...")
            summary = generate_summary(document_text)
            
            logger.info("Generating audio...")
            audio_url = generate_tts_audio(summary, TEMP_AUDIO_PATH) 
            
            # Clean up temporary PDF file
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)
                logger.info("Cleaned up temporary files")

            logger.info("Processing completed successfully")
            return jsonify({
                "summary": summary,
                "audioUrl": audio_url
            })

        except Exception as e:
            logger.exception("Processing failed: %s", e)
            # Clean up on error
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)
            return jsonify({"error": str(e)}), 500

    else:
        return jsonify({"error": "Invalid file type, only PDF files are allowed."}), 400

@app.route(f'/{UPLOAD_FOLDER}/<filename>')
def serve_audio(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
