import re
from typing import Dict, List

# more tolerant money token (allow stray glyphs like ■, —, etc.)
MONEY_TOKEN = r"(?:[₹$£€]|Rs\.?|INR|■|\u2013|\u2014)?"
MONEY_NUM = r"(?:[0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?)"
MONEY_RE = re.compile(rf"{MONEY_TOKEN}\s*({MONEY_NUM})")

# look for lines with total/amount keywords and then find the number on the same line
AMOUNT_LINE_RE = re.compile(
    r"(?i)^(.*\b(total amount|amount due|amount|total|payable|net amount)\b.*)$", re.MULTILINE
)

DATE_RE = re.compile(r"(?i)(date|bill date|billing date)\s*[:\-]?\s*([0-9]{1,2}[\/\-][0-9]{1,2}[\/\-][0-9]{2,4})")
DATE_TEXT_RE = re.compile(r"(?i)(date|bill date|billing date)\s*[:\-]?\s*([0-9]{1,2}[\s\-]?(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*[\s\-]?[0-9]{2,4})")
DUE_DATE_RE = re.compile(r"(?i)(due date|last date to pay|payment due)\s*[:\-]?\s*([0-9]{1,2}[\/\-][0-9]{1,2}[\/\-][0-9]{2,4})")

# vendor: accept "store:", "vendor:", "from:" tokens or fallback to first non-keyword line
VENDOR_RE = re.compile(
    r"(?i)(?:store|vendor|merchant|company|provider|service provider|electricity board|power corporation|utility|from)\s*[:\-]?\s*([A-Za-z0-9&.,() \-]{2,})"
)

ITEM_LINE_RE = re.compile(r"^\s*([A-Za-z0-9 .,_\-]{3,})\s+(\d+)\s*x\s+([0-9]+(?:\.[0-9]{2})?)", re.IGNORECASE)
ITEM_BULLET_RE = re.compile(
    r"^\s*[*•\-]\s*([A-Za-z0-9 ().,_\-]+?)\s*[–—\-:\u2013\u2014]\s*([₹$£€]?\s*\d+(?:\.\d{1,2})?)",
    re.IGNORECASE,
)


SUBTOTAL_RE = re.compile(r"(?i)subtotal\s*[:\-]?\s*([\W\s]{0,5}?(?:[₹$£€]|Rs\.?|INR|■)?\s*[0-9.,]+)")
GST_RE = re.compile(r"(?i)(gst|tax)\s*(?:\([^)]+\))?\s*[:\-]?\s*([\W\s]{0,5}?(?:[₹$£€]|Rs\.?|INR|■)?\s*[0-9.,]+)")

def _clean_number_token(tok: str) -> str:
    if not tok:
        return tok
    return tok.replace("₹", "").replace("$", "").replace("£", "").replace("€", "").replace("Rs.", "").replace("INR", "").replace("■", "").replace("\u2013", "").replace("\u2014", "").replace(",", "").strip()

def _parse_amount(text: str):
    # 1) look for lines with total/amount labels
    for m in AMOUNT_LINE_RE.finditer(text):
        line = m.group(1)
        # find first monetary number in that line
        mm = MONEY_RE.search(line)
        if mm:
            val = _clean_number_token(mm.group(1))
            try:
                return float(val)
            except Exception:
                continue

    # 2) try common explicit patterns (Total Amount: 745.50)
    m2 = re.search(r"(?i)total amount\s*[:\-]?\s*(?:[^\d\n\r]{0,3})\s*([0-9.,]+)", text)
    if m2:
        try:
            return float(_clean_number_token(m2.group(1)))
        except Exception:
            pass

    # 3) fallback: find all money-like tokens and choose the largest value (likely the total)
    found = [float(_clean_number_token(x)) for x in MONEY_RE.findall(text) if _clean_number_token(x)]
    if found:
        return max(found)

    return None

def _parse_date(text: str):
    m = DATE_RE.search(text)
    if m:
        return m.group(2)
    m2 = DATE_TEXT_RE.search(text)
    return m2.group(2) if m2 else None

def _parse_due_date(text: str):
    m = DUE_DATE_RE.search(text)
    return m.group(2) if m else None

def _parse_vendor(text: str):
    m = VENDOR_RE.search(text)
    if m:
        return m.group(1).strip()
    # fallback: first non-empty line that doesn't look like 'invoice' header
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        low = s.lower()
        if any(k in low for k in ["invoice", "bill", "date", "amount", "total", "subtotal", "gst"]):
            continue
        return s[:80]
    return None

def _parse_items(text: str) -> List[str]:
    items = []
    for line in text.splitlines():
        if ITEM_LINE_RE.match(line):
            items.append(line.strip())
        else:
            mb = ITEM_BULLET_RE.match(line)
            if mb:
                name = mb.group(1).strip()
                price = _clean_number_token(mb.group(2))
                items.append(f"{name} - {price}")
    return items[:50]

def _detect_bill_type(text: str) -> str:
    t = text.lower()
    if any(k in t for k in ["electricity", "power", "kwh", "units consumed"]):
        return "electricity"
    if any(k in t for k in ["water bill", "sewer", "consumption (kl)"]):
        return "water"
    if any(k in t for k in ["mobile", "postpaid", "prepaid recharge", "data usage"]):
        return "mobile"
    if any(k in t for k in ["invoice", "subtotal", "gst", "items", "qty x price", "shopping", "store", "invoice no"]):
        return "shopping"
    return "general"

def parse_bill_text(text: str) -> Dict:
    data = {
        "amount": _parse_amount(text),
        "date": _parse_date(text),
        "vendor": _parse_vendor(text),
        "items": _parse_items(text),
        "bill_type": _detect_bill_type(text),
        "due_date": _parse_due_date(text),
    }

    # try subtotal+tax fallback if amount still missing
    if data["amount"] is None:
        st = SUBTOTAL_RE.search(text)
        gst = GST_RE.search(text)
        try:
            subtotal = float(_clean_number_token(st.group(1))) if st else 0.0
            tax = float(_clean_number_token(gst.group(2))) if gst else 0.0
            if subtotal:
                data["amount"] = round(subtotal + tax, 2)
        except Exception:
            pass

    return data
