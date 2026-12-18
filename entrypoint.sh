#!/usr/bin/env bash
set -e

export DISPLAY=:99

# Clean up stale X11 locks
rm -f /tmp/.X99-lock /tmp/.X11-unix/X99

# Bypass Streamlit's interactive email prompt
mkdir -p /tmp/.streamlit
cat << 'EOF' > /tmp/.streamlit/credentials.toml
[general]
email = ""
EOF

# Start TigerVNC (virtual X server + VNC server in one native process on port 5900)
Xtigervnc :99 -geometry 1024x768 -depth 16 -rfbport 5900 -SecurityTypes None -localhost >/dev/null 2>&1 &
sleep 1

# Start lightweight window manager
fluxbox >/dev/null 2>&1 &

# Bridge noVNC on 0.0.0.0:6080 to TigerVNC at 127.0.0.1:5900
websockify --web=/usr/share/novnc/ 0.0.0.0:6080 127.0.0.1:5900 >/dev/null 2>&1 &

# Start Streamlit
exec streamlit run streamlit_app.py \
    --server.port=8501 \
    --server.address=0.0.0.0 \
    --browser.gatherUsageStats=false

