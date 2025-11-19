# Bill Insights (MVP)

End-to-end demo: upload PDFs, extract and parse text, store in MongoDB, and generate LLM insights. Backend: FastAPI (Python). Frontend: Next.js (React). DB: MongoDB. LLM: OpenAI.

## Prerequisites
- Python 3.11+
- Node.js 18+
- MongoDB running locally or in the cloud
- Optional: Tesseract OCR installed for scanned PDFs

## Run Backend
```bash
cd backend
python -m venv .venv && .venv\\Scripts\\activate
pip install -r requirements.txt
copy .env.example .env  # then edit
uvicorn app.main:app --reload --port 8000
```

## Run Frontend
```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000

## Notes
- OCR fallback requires Tesseract and poppler (for pdf2image). If unavailable, text-layer PDFs will still work.
- Configure `OPENAI_API_KEY` to enable insights.
