FROM python:3.11-slim

WORKDIR /app

# Install Python dependencies for both sapai-open and Windows-Copilot-API
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install Chromium and its Linux OS dependencies for Playwright
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1 xvfb xauth \
    && playwright install --with-deps chromium \
    && rm -rf /var/lib/apt/lists/*

# Copy your modified application code
COPY . .

# Expose Streamlit's port
EXPOSE 8501

# Run only Streamlit (since Copilot runs directly inside Python)
CMD ["streamlit", "run", "streamlit_app.py", "--server.port=8501", "--server.address=0.0.0.0", "--browser.gatherUsageStats=false"]

