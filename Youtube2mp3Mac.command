#!/bin/bash
# Double-click this file to start YouTube to MP3 and open the browser

APP_DIR="$(cd "$(dirname "$0")" && pwd)"

# Check if already running
if lsof -ti:7474 > /dev/null 2>&1; then
  open "http://localhost:7474"
  exit 0
fi

cd "$APP_DIR"
python3 app.py
