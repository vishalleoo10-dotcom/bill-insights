import os
from typing import List, Optional
from openai import AsyncOpenAI

try:
    import google.generativeai as genai  # type: ignore
except Exception:  # pragma: no cover
    genai = None  # Optional


def _get_client() -> Optional[AsyncOpenAI]:
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        return None
    return AsyncOpenAI(api_key=key)


def _use_gemini() -> bool:
    provider = (os.getenv("LLM_PROVIDER") or "").lower()
    return provider == "gemini"


def _use_fireworks() -> bool:
    provider = (os.getenv("LLM_PROVIDER") or "").lower()
    return provider == "fireworks"


def _get_fireworks_client() -> Optional[AsyncOpenAI]:
    key = os.getenv("FIREWORKS_API_KEY")
    if not key:
        return None
    # Fireworks exposes an OpenAI-compatible API
    return AsyncOpenAI(
        api_key=key,
        base_url=os.getenv("FIREWORKS_BASE_URL", "https://api.fireworks.ai/inference/v1"),
    )


def _format_for_prompt(bills: List[dict]) -> str:
    lines = ["Recent bills (newest first):"]
    for b in bills:
        lines.append(
            "- vendor: {vendor}, date: {date}, amount: {amount}, bill_type: {bill_type}, due_date: {due}".format(
                vendor=b.get("vendor"),
                date=b.get("date"),
                amount=b.get("amount"),
                bill_type=b.get("bill_type"),
                due=b.get("due_date"),
            )
        )
    return "\n".join(lines)


async def generate_insights(bills: List[dict]) -> str:
    guide = (
        "You are an AI finance assistant. Generate accurate insights strictly from the parsed bill data.\n"
        "ADAPT BASED ON BILL TYPE:\n"
        "\n"
        "=== SHOPPING BILLS ===\n"
        "- Use item list to summarize highest spend, categories, totals.\n"
        "- NO due date, NO late fees, NO overdue statements.\n"
        "- Payment is already done if a payment mode exists.\n"
        "\n"
        "=== ELECTRICITY / WATER / MOBILE / BROADBAND ===\n"
        "- Include due date reminders only if due_date exists.\n"
        "- Analyze usage trends if units exist.\n"
        "- Detect anomalies.\n"
        "\n"
        "=== GENERAL BILLS ===\n"
        "- Summaries only, no assumptions.\n"
        "\n"
        "OUTPUT STRICTLY:\n"
        "1. Summary of the Bill\n"
        "2. Billing Insights\n"
        "3. Item/Usage Insights (DO NOT say 'not available' if items exist)\n"
        "4. Payment Insights (ONLY if due date exists or utility bill type)\n"
        "5. General Insights (3 bullets)\n"
    )



    content = guide + "\n\n" + _format_for_prompt(bills)

    if _use_gemini():
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key or genai is None:
            return "LLM not configured. Set GOOGLE_API_KEY to enable Gemini insights."
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-1.5-flash")
        try:
            resp = await model.generate_content_async(content)
            return (resp.text or "").strip() or "No insights returned."
        except Exception as e:  # fallback to OpenAI if configured
            client = _get_client()
            if not client:
                return f"Gemini error: {e}"
            resp = await client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": content}],
                temperature=0.3,
            )
            return resp.choices[0].message.content.strip()

    # Fireworks path (OpenAI-compatible)
    if _use_fireworks():
        fw = _get_fireworks_client()
        if not fw:
            return "LLM not configured. Set FIREWORKS_API_KEY to enable Fireworks insights."
        model = os.getenv("FIREWORKS_MODEL", "accounts/fireworks/models/llama-v3p1-8b-instruct")
        resp = await fw.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": content}],
            temperature=0.3,
        )
        return resp.choices[0].message.content.strip()

    # OpenAI path
    client = _get_client()
    if not client:
        return "LLM not configured. Set OPENAI_API_KEY or GOOGLE_API_KEY to enable insights."
    resp = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": content}],
        temperature=0.3,
    )
    return resp.choices[0].message.content.strip()
