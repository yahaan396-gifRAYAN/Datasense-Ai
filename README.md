# DataSense AI
Dev: `cd backend && pip install -r requirements.txt && uvicorn main:app --reload` and `cd frontend && npm install && npm run dev`
Tests: `cd backend && pip install pytest httpx && pytest`
Production: `docker build -t datasense . && docker run -p 8000:8000 datasense` (one container serves API + site)
Uploads are stored on disk in DATA_DIR and deleted after 24 hours.
