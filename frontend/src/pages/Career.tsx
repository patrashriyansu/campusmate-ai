import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { FileText, Trophy } from "lucide-react";
import { api } from "../services/api";
import type { InterviewAnswer, InterviewSession, StudentProfile } from "../types";

export default function Career() {
  const [profile, setProfile] = useState<StudentProfile | null>(null);
  const [session, setSession] = useState<InterviewSession | null>(null);
  const [answer, setAnswer] = useState("");
  const [lastResult, setLastResult] = useState<InterviewAnswer | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.students.me().then(setProfile).catch(() => undefined);
    api.interview.active().then(setSession).catch(() => undefined);
  }, []);

  const startMock = async () => {
    setBusy(true);
    try {
      const s = await api.interview.start({
        company: profile?.target_companies?.[0] ?? "Amazon",
        role: profile?.target_role ?? "Software Engineer",
        experience_level: "fresher",
      });
      setSession(s);
      setLastResult(null);
      setAnswer("");
    } finally {
      setBusy(false);
    }
  };

  const submitAnswer = async () => {
    if (!session || !answer.trim() || busy) return;
    setBusy(true);
    try {
      const res = await api.interview.answer(session.id, answer.trim());
      setLastResult(res);
      setAnswer("");
      const updated = await api.interview.active();
      setSession(updated);
    } finally {
      setBusy(false);
    }
  };

  const currentQuestion =
    session && session.questions.length > 0
      ? session.questions[session.question_index] ?? null
      : null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Career</h1>
        <p className="text-sm text-slate-500">Target-role guidance, resume insights and mock interviews.</p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card space-y-4">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
            <Trophy size={16} /> Your profile
          </h2>
          <div className="grid grid-cols-2 gap-3 text-sm">
            <div>
              <p className="text-xs text-slate-400">Target role</p>
              <p className="font-medium text-slate-800">{profile?.target_role || "Software Engineer"}</p>
            </div>
            <div>
              <p className="text-xs text-slate-400">Course</p>
              <p className="font-medium text-slate-800">{profile?.course || "B.Tech CSE"}</p>
            </div>
            <div>
              <p className="text-xs text-slate-400">Semester</p>
              <p className="font-medium text-slate-800">{profile?.semester ?? 4}</p>
            </div>
            <div>
              <p className="text-xs text-slate-400">College</p>
              <p className="font-medium text-slate-800">{profile?.college || "IIT Bombay"}</p>
            </div>
          </div>
          {profile?.skills?.length ? (
            <div>
              <p className="mb-1.5 text-xs text-slate-400">Skills</p>
              <div className="flex flex-wrap gap-1.5">
                {profile.skills.map((s) => (
                  <span key={s} className="chip-brand">{s}</span>
                ))}
              </div>
            </div>
          ) : null}
          {profile?.target_companies?.length ? (
            <div>
              <p className="mb-1.5 text-xs text-slate-400">Target companies</p>
              <div className="flex flex-wrap gap-1.5">
                {profile.target_companies.map((c) => (
                  <span key={c} className="chip">{c}</span>
                ))}
              </div>
            </div>
          ) : null}
          <div className="flex gap-2">
            <Link to="/app/resume" className="btn-ghost text-sm">
              <FileText size={16} /> Analyze resume
            </Link>
            <Link to="/app/settings" className="btn-ghost text-sm">
              Edit profile
            </Link>
          </div>
        </div>

        <div className="card space-y-4">
          <h2 className="text-sm font-semibold text-slate-900">Mock interview</h2>
          {!session && (
            <div className="space-y-3">
              <p className="text-sm text-slate-500">
                Practice a guided interview. Each answer is scored with instant feedback.
              </p>
              <button className="btn-primary" onClick={() => void startMock()} disabled={busy}>
                Start mock interview
              </button>
            </div>
          )}

          {session && currentQuestion && (
            <div className="space-y-3">
              <p className="text-xs text-slate-400">
                {session.company || "General"} · {session.role || "SWE"} · Q{session.question_index + 1}/{session.questions.length}
              </p>
              <p className="rounded-xl border border-brand-100 bg-brand-50 px-4 py-3 text-sm font-medium text-slate-800">
                {currentQuestion}
              </p>
              <textarea
                className="input min-h-24"
                placeholder="Type your answer…"
                value={answer}
                onChange={(e) => setAnswer(e.target.value)}
              />
              <button className="btn-primary" onClick={() => void submitAnswer()} disabled={busy || !answer.trim()}>
                Submit answer
              </button>
            </div>
          )}

          {session && !currentQuestion && (
            <p className="text-sm text-slate-500">Interview complete! 🎉</p>
          )}

          {lastResult && (
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm">
              <div className="mb-1 flex items-center justify-between">
                <p className="font-semibold text-slate-800">Score: {lastResult.score}/10</p>
                <span className="chip">{lastResult.question_index + 1} answered</span>
              </div>
              <p className="text-slate-600">{lastResult.feedback}</p>
              {lastResult.improvement && (
                <p className="mt-1 text-xs text-slate-400">Tip: {lastResult.improvement}</p>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
