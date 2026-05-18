# Youtube2mp3Mac

A simple YouTube to MP3 converter for Mac. Paste a URL, click convert — the MP3 is saved to `~/Downloads`.

Built with Python's built-in HTTP server and [yt-dlp](https://github.com/yt-dlp/yt-dlp). No Electron, no Node.js — just Python.

![UI: dark card with URL input, progress bar, and convert button](https://img.shields.io/badge/platform-macOS-lightgrey) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)

## Features

- Real-time progress bar with download speed and ETA
- Automatically opens in your browser on start
- Desktop shortcut for one-click launch
- Auto-retries with updated yt-dlp on 403 errors

## Requirements

- macOS with Python 3 (pre-installed)
- [ffmpeg](https://ffmpeg.org/) for MP3 conversion

## Installation

**1. Install ffmpeg** (requires [Homebrew](https://brew.sh)):

```bash
brew install ffmpeg
```

**2. Install yt-dlp:**

```bash
pip3 install yt-dlp
```

**3. Clone the repo:**

```bash
git clone https://github.com/larskill/Youtube2mp3Mac.git
cd Youtube2mp3Mac
```

**4. Install the desktop shortcut:**

```bash
bash install.sh
```

This places a `Youtube2mp3Mac.command` file on your Desktop.

## Usage

**Option A — Desktop shortcut:**  
Double-click `Youtube2mp3Mac.command` on your Desktop. The app starts and opens `http://localhost:7474` in your browser automatically.

**Option B — Terminal:**

```bash
cd ~/youtube-to-mp3
python3 app.py
```

Then paste a YouTube URL, press Enter or click **Konverter til MP3**.  
The finished MP3 is saved to `~/Downloads`.

## Stopping the app

Press `Ctrl+C` in the Terminal window (or close the Terminal window from the shortcut).
