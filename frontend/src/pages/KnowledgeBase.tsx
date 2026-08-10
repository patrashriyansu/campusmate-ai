import { useEffect, useState, type FormEvent } from "react";
import { Brain, Search, Upload } from "lucide-react";
import { api } from "../services/api";
import type { Document, RagResult } from "../types";

export default function KnowledgeBase() {
  const [docs, setDocs] = useState<Document[]>([]);
  const [file, setFile] = useState<File | null>(null);
  const [query, setQuery] = useState("");
  const [result, setResult] = useState<RagResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = () => api.documents.list().then(setDocs).catch(() => undefined);
  useEffect(() => {
    void load();
  }, []);

  const upload = async (e: FormEvent) => {
    e.preventDefault();
    if (!file || busy) return;
    setBusy(true);
    setError(null);
    try {
      await api.documents.upload(file);
      setFile(null);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setBusy(false);
    }
  };

  const ask = async (e: FormEvent) => {
    e.preventDefault();
    if (!query.trim() || busy) return;
    setBusy(true);
    setError(null);
    try {
      const res = await api.documents.query(query.trim());
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Query failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Knowledge Base</h1>
        <p className="text-sm text-slate-500">
          Ask questions about college rules, the academic calendar, placements and more.
        </p>
      </div>

      <form onSubmit={ask} className="card">
        <div className="flex flex-col gap-3 sm:flex-row">
          <input
            className="input flex-1"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="e.g. What documents are needed for internship registration?"
          />
          <button className="btn-primary" disabled={busy || !query.trim()}>
            <Search size={16} /> Ask
          </button>
        </div>
        {error && <p className="mt-3 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
      </form>

      {result && (
        <div className="card space-y-3">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-slate-100">
            <Brain size={16} /> Answer
          </h2>
          <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-700 dark:text-slate-300">
            {typeof result.answer === "string" ? result.answer : JSON.stringify(result.answer)}
          </p>
          {result.sources.length > 0 && (
            <div>
              <p className="mb-1.5 text-xs font-semibold text-slate-400">Sources</p>
              <div className="space-y-2">
                {result.sources.map((s, i) => (
                  <div key={i} className="rounded-xl border border-slate-100 bg-slate-50 px-3 py-2 dark:border-slate-800 dark:bg-slate-900">
                    <p className="text-xs font-semibold text-brand-700 dark:text-brand-300">
                      {typeof s.title === "string" ? s.title : JSON.stringify(s.title)}
                    </p>
                    <p className="line-clamp-2 text-sm text-slate-500 dark:text-slate-400">
                      {typeof s.content === "string" ? s.content : JSON.stringify(s.content)}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      <form onSubmit={upload} className="card flex flex-col gap-3 sm:flex-row sm:items-end">
        <div className="flex-1">
          <label className="label">Upload a document (PDF, DOCX or TXT)</label>
          <input
            type="file"
            accept=".pdf,.docx,.txt"
            className="input"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />
        </div>
        <button className="btn-primary" disabled={busy || !file}>
          <Upload size={16} /> Upload
        </button>
      </form>

      <div className="card divide-y divide-slate-100 p-0">
        <p className="px-5 py-3 text-xs font-semibold uppercase tracking-wide text-slate-400">
          College knowledge base ({docs.length} documents)
        </p>
        {docs.length === 0 && <p className="p-5 text-sm text-slate-400">No documents yet.</p>}
        {docs.map((d) => (
          <div key={d.id} className="flex items-center justify-between px-5 py-3">
            <div>
              <p className="text-sm font-medium text-slate-800">{d.title}</p>
              <p className="text-xs text-slate-400">{d.filename} · added {new Date(d.created_at).toLocaleDateString()}</p>
            </div>
            <span className="chip">{d.file_type}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
