#!/bin/bash
pip install --upgrade pip
pip install -r requirements.txt
# Verify yt-dlp is installed
yt-dlp --version || echo "yt-dlp installation failed"
