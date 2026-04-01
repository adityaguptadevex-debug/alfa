#!/usr/bin/env bash
set -euo pipefail

python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 &
exec streamlit run frontend/streamlit_app.py \
  --server.address 0.0.0.0 \
  --server.port "${PORT:-7860}" \
  --server.enableXsrfProtection false \
  --server.enableCORS false \
  --server.maxUploadSize 50
