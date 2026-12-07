# 1. Start from an official lightweight Linux + Python 3.11 image
FROM python:3.11-slim

# 2. Prevent Python from writing .pyc files and ensure logs print immediately
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# 3. Create and move into /app inside the container
WORKDIR /app

# 4. Copy ONLY requirements.txt first (enables Docker layer caching)
COPY requirements.txt .

# 5. Install Python dependencies inside the container
RUN pip install --no-cache-dir -r requirements.txt

# 6. Copy your project code and data/processed/ into /app
COPY . .

# 7. Pre-download the embedding model & build the Qdrant vector DB during build
#    (Requires data/processed/chunks.json to be present)
RUN python -m retrieval.vector_store

# 8. Tell Docker that Streamlit listens on port 8501
EXPOSE 8501

# 9. Launch Streamlit listening on all network interfaces (0.0.0.0)
CMD ["python", "-m", "streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]