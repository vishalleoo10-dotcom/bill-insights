"use client";
import { useState } from "react";
import { uploadBill } from "../lib/api";

export default function UploadForm({ onUploaded }: { onUploaded: () => void }) {
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      await uploadBill(file);
      setFile(null);
      onUploaded();
    } catch (e: any) {
      setError(e?.message || "Upload failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <form onSubmit={submit} style={{ display: 'flex', gap: 12, alignItems: 'center' }}>
      <input
        type="file"
        accept="application/pdf"
        onChange={(e) => setFile(e.target.files?.[0] || null)}
      />
      <button disabled={!file || busy} type="submit">{busy ? 'Uploading…' : 'Upload PDF'}</button>
      {error && <span style={{ color: 'crimson' }}>{error}</span>}
    </form>
  );
}
