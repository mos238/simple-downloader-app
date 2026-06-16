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

# Set up logging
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
            logger.error("No URL provided")
            return jsonify({'error': 'No URL provided'}), 400
        
        url = clean_url(url)
        logger.info(f"Downloading: {url}")
        
        # Check if yt-dlp is installed
        try:
            version_check = subprocess.run(['yt-dlp', '--version'], capture_output=True, text=True)
            logger.info(f"yt-dlp version: {version_check.stdout.strip()}")
        except FileNotFoundError:
            logger.error("yt-dlp not found!")
            return jsonify({'error': 'yt-dlp not installed on server'}), 500
        
        filename = f"{uuid.uuid4().hex}.mp4"
        filepath = os.path.join(DOWNLOAD_FOLDER, filename)
        
        # Try with best quality
        cmd = [
            'yt-dlp',
            '-f', 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            '--merge-output-format', 'mp4',
            '--no-warnings',
            '--quiet',
            '-o', filepath,
            url
        ]
        
        logger.info(f"Running: {' '.join(cmd)}")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        
        if result.returncode != 0:
            error_msg = result.stderr if result.stderr else "Unknown error"
            logger.error(f"yt-dlp error: {error_msg}")
            
            # Try fallback format
            logger.info("Trying fallback format...")
            cmd_fallback = [
                'yt-dlp',
                '-f', 'best',
                '--no-warnings',
                '--quiet',
                '-o', filepath,
                url
            ]
            result = subprocess.run(cmd_fallback, capture_output=True, text=True, timeout=180)
            
            if result.returncode != 0:
                error_msg = result.stderr if result.stderr else "Unknown error"
                logger.error(f"Fallback also failed: {error_msg}")
                return jsonify({'error': f'Download failed: {error_msg[:100]}'}), 500
        
        if os.path.exists(filepath) and os.path.getsize(filepath) > 0:
            size_mb = os.path.getsize(filepath) / (1024 * 1024)
            logger.info(f"Download successful: {size_mb:.2f} MB")
            return send_file(
                filepath,
                as_attachment=True,
                download_name=f"video_{uuid.uuid4().hex[:8]}.mp4"
            )
        else:
            logger.error("File not created")
            return jsonify({'error': 'File not created'}), 500
            
    except subprocess.TimeoutExpired:
        logger.error("Download timeout")
        return jsonify({'error': 'Download timed out (3 minutes)'}), 500
    except Exception as e:
        logger.error(f"Error: {str(e)}")
        return jsonify({'error': str(e)}), 500
    finally:
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except:
                pass

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5002)
