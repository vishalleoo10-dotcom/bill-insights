# Bill Insights - Backend (FastAPI)

## Setup
1. Create and activate a Python 3.11+ venv.
2. `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and set values.
   - Ensure MongoDB is running and reachable via `MONGODB_URI`.
   - Optional: Install Tesseract OCR for better results on scanned PDFs.
4. Run: `uvicorn app.main:app --reload --port 8000`

## API
- POST `/api/upload` multipart form field `file` (PDF). Returns stored bill and insights.
- GET `/api/bills` list bills.
- GET `/api/bills/{id}` single bill.
