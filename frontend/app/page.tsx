"use client";
import { useEffect, useState } from "react";
import UploadForm from "../components/UploadForm";
import { listBills } from "../lib/api";
import ReactMarkdown from "react-markdown";

export default function Page() {
  const [bills, setBills] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);

  const refresh = async () => {
    setLoading(true);
    const data = await listBills();
    setBills(data?.bills || []);
    setLoading(false);
  };

  useEffect(() => {
    refresh();
  }, []);

  return (
    <div className="space-y-6">
      <section className="card p-6">
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <h2 className="text-xl font-semibold">Upload your bill</h2>
            <p className="text-sm text-gray-500">PDF only. We parse and generate insights instantly.</p>
          </div>
          <UploadForm onUploaded={refresh} />
        </div>
      </section>

      <section>
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-lg font-semibold">Recent bills</h2>
          <button className="btn-primary" onClick={refresh} disabled={loading}>{loading ? "Refreshing…" : "Refresh"}</button>
        </div>

        {loading && <div className="text-gray-500">Loading…</div>}
        {!loading && bills.length === 0 && (
          <div className="card p-8 text-center text-gray-600">No bills yet. Upload your first PDF.</div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {bills.map((b) => (
            <div key={b._id} className="card p-5">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <div className="text-sm text-gray-500">Vendor</div>
                  <div className="font-medium">{b.vendor || "—"}</div>
                </div>
                <div className="text-right">
                  <div className="text-sm text-gray-500">Amount</div>
                  <div className="font-semibold">{b.amount ?? "—"}</div>
                </div>
              </div>
              <div className="mt-2 grid grid-cols-2 text-sm text-gray-600">
                <div>Date: {b.date || "—"}</div>
                <div>Type: {b.bill_type || "—"}</div>
              </div>

              {b.insights && (
                <div className="mt-4">
                  <div className="text-sm font-medium mb-2">Insights</div>
                  <div className="prose prose-sm max-w-none">
                    <ReactMarkdown>{b.insights}</ReactMarkdown>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
