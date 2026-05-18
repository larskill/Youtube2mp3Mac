#!/bin/bash
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# Generate shortcut with the correct absolute path embedded
cat > ~/Desktop/Youtube2mp3Mac.command << EOF
#!/bin/bash
if lsof -ti:7474 > /dev/null 2>&1; then
  open "http://localhost:7474"
  exit 0
fi
cd "$SCRIPT_DIR"
python3 app.py
EOF

chmod +x ~/Desktop/Youtube2mp3Mac.command

echo "Snarvei installert på skrivebordet!"
echo "Dobbeltklikk Youtube2mp3Mac.command for å starte appen."
