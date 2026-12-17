FROM python:3.11-slim

WORKDIR /app


# Store Playwright browsers in a shared path accessible to any --user ID
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright \
    HOME=/tmp \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false	

# Install Python dependencies for both sapai-open and Windows-Copilot-API
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install Chromium and its Linux OS dependencies for Playwright
# Install Playwright Chromium + TigerVNC (all-in-one X server + VNC) + noVNC
RUN apt-get update && apt-get install -y --no-install-recommends \
    libatomic1 \
    tigervnc-standalone-server \
    novnc \
    websockify \
    fluxbox \
    && playwright install --with-deps chromium \
    && chmod -R 755 /ms-playwright \
    && mkdir -p /tmp/.X11-unix && chmod 1777 /tmp/.X11-unix \
    && rm -rf /var/lib/apt/lists/*

# Copy your modified application code
COPY . .
RUN chmod +x entrypoint.sh
# Expose Streamlit's port
EXPOSE 8501 6080

# Pre-create X11 socket directory with sticky bit so non-root Xvfb & x11vnc can connect
RUN mkdir -p /tmp/.X11-unix && chmod 1777 /tmp/.X11-unix

# Run only Streamlit (since Copilot runs directly inside Python)
#CMD ["streamlit", "run", "streamlit_app.py", "--server.port=8501", "--server.address=0.0.0.0", "--browser.gatherUsageStats=false"]
CMD ["./entrypoint.sh"]
