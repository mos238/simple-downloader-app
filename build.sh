#!/bin/bash
echo "=== Installing Python 3.11 dependencies ==="
pip install --upgrade pip==24.0
pip install --no-cache-dir -r requirements.txt
echo "=== Installing yt-dlp from pip ==="
pip install --no-cache-dir yt-dlp==2023.12.30
echo "=== Verifying installations ==="
python -c "import yt_dlp; print(f'yt-dlp version: {yt_dlp.__version__}')" || echo "yt-dlp installation failed"
python -c "import flask; print(f'Flask version: {flask.__version__}')"
