const BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

export async function uploadBill(file: File) {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${BASE}/api/upload`, { method: 'POST', body: form });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function listBills() {
  const res = await fetch(`${BASE}/api/bills`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}
