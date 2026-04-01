---
title: Resume AI
emoji: "📄"
colorFrom: blue
colorTo: green
sdk: docker
app_port: 7860
---

# Resume AI

Resume AI is a Streamlit frontend backed by a FastAPI API for tailoring an existing resume or generating a new one from scratch with an LLM provider.

## Local run

1. Create a virtual environment.
2. Install dependencies from `requirements.txt`.
3. Start the API:

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

4. In a second terminal, start Streamlit:

```bash
streamlit run frontend/streamlit_app.py
```

If your API is not on `http://127.0.0.1:8000/api`, set `RESUME_AI_API_BASE` before starting Streamlit.

## Free deploy

The easiest free deployment target for this repo is a Docker-based Hugging Face Space.

1. Create a new Space and choose `Docker`.
2. Upload this repository.
3. The included `Dockerfile` and `start.sh` will start FastAPI on port `8000` and Streamlit on the public Space port `7860`.
4. Add your API keys in the app UI when using it. Keys are not stored by the app.
5. The Space uses `requirements-space.txt`, a slimmer dependency set for free-hosted builds.
6. The free-hosted build defaults to `docx` output instead of `pdf` to keep the image lightweight and easier to build.

## Environment variables

- `RESUME_AI_API_BASE`: API base URL used by the Streamlit frontend. Defaults to `http://127.0.0.1:8000/api`.
- `PORT`: public Streamlit port for container platforms. Defaults to `7860`.
