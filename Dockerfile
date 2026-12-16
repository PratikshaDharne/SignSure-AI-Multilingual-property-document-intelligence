FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /srv

RUN apt-get update && apt-get install -y --no-install-recommends \
      tesseract-ocr tesseract-ocr-eng tesseract-ocr-hin tesseract-ocr-mar \
      libgl1 libglib2.0-0 curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install -r requirements.txt opencv-python-headless

COPY app ./app
COPY frontend ./frontend
COPY scripts ./scripts
COPY samples ./samples

RUN useradd -m appuser && mkdir -p /srv/data && chown -R appuser /srv
USER appuser
ENV DATA_DIR=/srv/data
# Train/cache the baseline classifier at build time so first start is fast
RUN python -c "from app.services.classifier import get_model; get_model()"

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --retries=5 CMD curl -fs http://localhost:8000/api/health || exit 1
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
