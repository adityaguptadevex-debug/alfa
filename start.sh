#!/usr/bin/env bash
set -euo pipefail

python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2 --timeout-keep-alive 60 &

# Wait for FastAPI backend to be ready on port 8000
python -c "import time, urllib.request; 
for _ in range(30):
    try:
        if urllib.request.urlopen('http://127.0.0.1:8000/health').getcode() == 200:
            print('FastAPI backend is ready!')
            break
    except Exception:
        pass
    time.sleep(1)"

exec streamlit run frontend/streamlit_app.py \
  --server.address 0.0.0.0 \
  --server.port "${PORT:-7860}" \
  --server.enableXsrfProtection false \
  --server.enableCORS false \
  --server.maxUploadSize 50

