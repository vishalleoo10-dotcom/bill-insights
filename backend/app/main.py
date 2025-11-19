import os
import tempfile
from datetime import datetime
from typing import List, Optional

import orjson
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from .services.extractor import extract_text_from_pdf
from .services.parser import parse_bill_text
from .services.llm import generate_insights
from .services.db import get_db

load_dotenv()

app = FastAPI(title="Bill Insights API", default_response_class=JSONResponse)

origins = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in origins],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class Bill(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    vendor: Optional[str] = None
    amount: Optional[float] = None
    date: Optional[str] = None
    items: Optional[List[str]] = None
    raw_text: str
    insights: Optional[str] = None
    created_at: datetime

    class Config:
        populate_by_name = True
        json_loads = orjson.loads
        json_dumps = lambda v, *, default: orjson.dumps(v, default=default).decode()


@app.on_event("startup")
async def startup():
    # Warm up db
    await get_db().command("ping")


@app.post("/api/upload")
async def upload_bill(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    # Save to temp for parsers
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        text = await extract_text_from_pdf(tmp_path)
        parsed = parse_bill_text(text)

        doc = {
            "vendor": parsed.get("vendor"),
            "amount": parsed.get("amount"),
            "date": parsed.get("date"),
            "items": parsed.get("items", []),
            "bill_type": parsed.get("bill_type"),
            "due_date": parsed.get("due_date"),
            "raw_text": text,
            "created_at": datetime.utcnow(),
        }

        db = get_db()
        res = await db["bills"].insert_one(doc)
        doc["_id"] = str(res.inserted_id)

        # Generate insights for this specific bill only
        insights = await generate_insights([doc])
        await db["bills"].update_one({"_id": res.inserted_id}, {"$set": {"insights": insights}})
        doc["insights"] = insights

        return {"message": "Uploaded and processed", "bill": doc}
    finally:
        try:
            os.remove(tmp_path)
        except Exception:
            pass


@app.get("/api/bills")
async def list_bills():
    db = get_db()
    cursor = db["bills"].find({}, sort=[("created_at", -1)])
    items = []
    async for d in cursor:
        d["_id"] = str(d["_id"])  # JSON-safe id
        items.append(d)
    return {"bills": items}


@app.get("/api/bills/{bill_id}")
async def get_bill(bill_id: str):
    from bson import ObjectId

    db = get_db()
    try:
        oid = ObjectId(bill_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid id")

    doc = await db["bills"].find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=404, detail="Not found")
    doc["_id"] = str(doc["_id"])  # JSON-safe id
    return {"bill": doc}
