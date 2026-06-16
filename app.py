from flask import Flask, render_template, request, send_file, jsonify
from flask_cors import CORS
import os
import uuid
import re
import subprocess
import logging
import sys

app = Flask(__name__)
CORS(app)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DOWNLOAD_FOLDER = 'downloads'
os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)

def clean_url(url):
    url = url.strip()
    if 'youtu.be' in url:
        match = re.search(r'youtu\.be/([a-zA-Z0-9_-]+)', url)
        if match:
            return f'https://www.youtube.com/watch?v={match.group(1)}'
    if 'youtube.com' in url:
        url = re.sub(r'[?&](si|feature|list|index|pp|is|emb|utm|ab_channel)=[^&]*', '', url)
        url = re.sub(r'[?&]$', '', url)
    return url

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/download', methods=['POST'])
def download():
    try:
        data = request.json
        url = data.get('url')
        
        if not url:
            return jsonify({'error': 'No URL provided'}), 400
        
        url = clean_url(url)
        logger.info(f"Downloading: {url}")
        
        # Try using python yt-dlp library first
        try:
            import yt_dlp
            logger.info(f"yt-dlp version: {yt_dlp.__version__}")
            
            ydl_opts = {
                'format': 'bestvideo+bestaudio/best',
                'merge_output_format': 'mp4',
                'outtmpl': os.path.join(DOWNLOAD_FOLDER, '%(title)s_%(id)s.%(ext)s'),
                'quiet': True,
                'no_warnings': True,
                'nocheckcertificate': True,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                downloaded_file = ydl.prepare_filename(info)
                if not os.path.exists(downloaded_file):
                    return jsonify({'error': 'File not created'}), 500
                
                return send_file(
                    downloaded_file,
                    as_attachment=True,
                    download_name=f"video_{uuid.uuid4().hex[:8]}.mp4"
                )
                
        except ImportError:
            logger.error("yt-dlp library not found, trying subprocess")
            # Fallback to subprocess
            filename = f"{uuid.uuid4().hex}.mp4"
            filepath = os.path.join(DOWNLOAD_FOLDER, filename)
            
            cmd = [
                'yt-dlp',
                '-f', 'bestvideo+bestaudio/best',
                '--merge-output-format', 'mp4',
                '--no-warnings',
                '--quiet',
                '--no-check-certificate',
                '-o', filepath,
                url
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
            
            if result.returncode != 0:
                return jsonify({'error': f'Download failed: {result.stderr[:100]}'}), 500
            
            if not os.path.exists(filepath) or os.path.getsize(filepath) == 0:
                return jsonify({'error': 'File not created'}), 500
            
            return send_file(
                filepath,
                as_attachment=True,
                download_name=f"video_{uuid.uuid4().hex[:8]}.mp4"
            )
            
    except subprocess.TimeoutExpired:
        return jsonify({'error': 'Download timed out'}), 500
    except Exception as e:
        logger.error(f"Error: {str(e)}")
        return jsonify({'error': str(e)}), 500
    finally:
        # Clean up downloads folder after sending
        try:
            for f in os.listdir(DOWNLOAD_FOLDER):
                filepath = os.path.join(DOWNLOAD_FOLDER, f)
                if os.path.isfile(filepath):
                    os.remove(filepath)
        except:
            pass

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5002)
