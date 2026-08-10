import { useEffect, useState, type FormEvent } from "react";
import { FileText, Gauge, Upload, CheckCircle2, AlertCircle } from "lucide-react";
import { api } from "../services/api";
import type { Resume } from "../types";

export default function ResumeAnalyzer() {
  const [resume, setResume] = useState<Resume | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [role, setRole] = useState("Software Engineer");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.resume.latest().then(setResume).catch(() => undefined);
  }, []);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!file || busy) return;
    setBusy(true);
    setError(null);
    try {
      const res = await api.resume.analyze(file, role);
      setResume(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Analysis failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Resume Analyzer</h1>
        <p className="text-sm text-slate-500">Upload your resume (PDF, DOCX or TXT) for an ATS-style analysis.</p>
      </div>

      <form onSubmit={submit} className="card space-y-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="label">Resume file</label>
            <input
              type="file"
              accept=".pdf,.docx,.txt"
              className="input"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              required
            />
          </div>
          <div>
            <label className="label">Target role</label>
            <input className="input" value={role} onChange={(e) => setRole(e.target.value)} />
          </div>
        </div>
        <button className="btn-primary" disabled={busy || !file}>
          <Upload size={16} /> {busy ? "Analyzing…" : "Analyze resume"}
        </button>
        {error && <p className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
      </form>

      {resume && (
        <div className="space-y-6">
          <div className="card">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div className="flex items-center gap-3">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
                  <FileText size={22} />
                </div>
                <div>
                  <p className="font-semibold text-slate-900">{resume.filename}</p>
                  <p className="text-xs text-slate-400">Analyzed {new Date(resume.created_at).toLocaleString()}</p>
                </div>
              </div>
              <div className="flex items-center gap-2 rounded-2xl border border-slate-200 px-4 py-2">
                <Gauge size={20} className={resume.ats_score >= 70 ? "text-green-500" : resume.ats_score >= 50 ? "text-amber-500" : "text-red-500"} />
                <div>
                  <p className="text-2xl font-extrabold leading-none text-slate-900">{resume.ats_score}</p>
                  <p className="text-[11px] font-medium text-slate-400">ATS score / 100</p>
                </div>
              </div>
            </div>
            {resume.summary && <p className="mt-4 text-sm leading-relaxed text-slate-600">{resume.summary}</p>}
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <div className="card">
              <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-900">
                <CheckCircle2 size={16} className="text-green-500" /> Detected skills
              </h2>
              <div className="flex flex-wrap gap-1.5">
                {resume.skills.map((s) => (
                  <span key={s} className="chip-brand">{s}</span>
                ))}
              </div>
            </div>
            <div className="card">
              <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-900">
                <AlertCircle size={16} className="text-amber-500" /> Missing for target role
              </h2>
              {resume.missing_skills.length === 0 ? (
                <p className="text-sm text-slate-400">Nothing missing — great coverage!</p>
              ) : (
                <div className="flex flex-wrap gap-1.5">
                  {resume.missing_skills.map((s) => (
                    <span key={s} className="chip">{s}</span>
                  ))}
                </div>
              )}
            </div>
          </div>

          {resume.analysis && Object.keys(resume.analysis).length > 0 && (
            <div className="card">
              <h2 className="mb-3 text-sm font-semibold text-slate-900 dark:text-slate-100">Detailed feedback</h2>
              <ul className="space-y-2 text-sm text-slate-600 dark:text-slate-300">
                {Object.entries(resume.analysis).map(([key, value]) => {
                  let formatted = "N/A";
                  if (Array.isArray(value)) {
                    formatted = value.map((v) => (typeof v === "object" ? JSON.stringify(v) : String(v))).join(", ");
                  } else if (typeof value === "object" && value !== null) {
                    formatted = Object.entries(value)
                      .map(([k, v]) => `${k}: ${typeof v === "object" ? JSON.stringify(v) : String(v)}`)
                      .join("; ");
                  } else {
                    formatted = String(value ?? "N/A");
                  }

                  return (
                    <li key={key} className="flex flex-col gap-1 sm:flex-row sm:gap-2">
                      <span className="font-semibold capitalize text-slate-800 dark:text-slate-200">{key.replace(/_/g, " ")}:</span>
                      <span className="text-slate-600 dark:text-slate-400">{formatted}</span>
                    </li>
                  );
                })}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
