FROM python:3.11-slim

WORKDIR /app

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PORT=7860
ENV RESUME_AI_API_BASE=http://127.0.0.1:8000/api
ENV RESUME_AI_ENABLE_PDF=true

# System deps for WeasyPrint PDF rendering + OCR
RUN apt-get update && apt-get install -y --no-install-recommends \
    shared-mime-info \
    tesseract-ocr \
    libpango-1.0-0 \
    libpangocairo-1.0-0 \
    libgdk-pixbuf-2.0-0 \
    libffi-dev \
    libcairo2 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-space.txt .
RUN pip install --no-cache-dir -r requirements-space.txt

COPY . .

EXPOSE 7860

CMD ["bash", "start.sh"]
