import { useEffect, useState, type FormEvent } from "react";
import { GraduationCap, Trash2 } from "lucide-react";
import { api } from "../services/api";
import type { StudyPlan } from "../types";

interface DayPlan {
  day: number;
  date: string;
  sessions: { subject: string; topic: string; hours: number }[];
}

export default function StudyPlanner() {
  const [plans, setPlans] = useState<StudyPlan[]>([]);
  const [subjects, setSubjects] = useState("DSA, DBMS");
  const [examDates, setExamDates] = useState("");
  const [hours, setHours] = useState(3);
  const [busy, setBusy] = useState(false);

  const load = () => api.study.list().then(setPlans).catch(() => undefined);
  useEffect(() => {
    void load();
  }, []);

  const create = async (e: FormEvent) => {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    try {
      const examDatesMap: Record<string, string> = {};
      const split = subjects.split(",").map((s) => s.trim()).filter(Boolean);
      const dates = examDates.split(",").map((d) => d.trim());
      split.forEach((s, i) => {
        const d = dates[i] ?? "";
        if (d) {
          const parsed = new Date(d);
          if (!Number.isNaN(+parsed)) examDatesMap[s] = parsed.toISOString().slice(0, 10);
        }
      });
      await api.study.create({ subjects: split, exam_dates: examDatesMap, daily_hours: hours });
      await load();
    } finally {
      setBusy(false);
    }
  };

  const remove = async (id: number) => {
    await api.study.remove(id);
    await load();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Study Planner</h1>
        <p className="text-sm text-slate-500">
          Tell it your subjects and exam dates — CampusMate builds a day-by-day plan.
        </p>
      </div>

      <form onSubmit={create} className="card grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="sm:col-span-2">
          <label className="label">Subjects (comma separated)</label>
          <input className="input" value={subjects} onChange={(e) => setSubjects(e.target.value)} placeholder="DSA, DBMS, OS" />
        </div>
        <div>
          <label className="label">Exam dates (ISO, optional)</label>
          <input className="input" value={examDates} onChange={(e) => setExamDates(e.target.value)} placeholder="2026-08-14, 2026-08-17" />
        </div>
        <div>
          <label className="label">Hours per day</label>
          <input type="number" min={1} max={24} className="input" value={hours} onChange={(e) => setHours(Number(e.target.value))} />
        </div>
        <div className="sm:col-span-2 lg:col-span-4">
          <button className="btn-primary" disabled={busy}>
            <GraduationCap size={16} /> Build study plan
          </button>
        </div>
      </form>

      <div className="grid gap-6 lg:grid-cols-2">
        {plans.length === 0 && (
          <p className="card text-sm text-slate-400">
            No study plans yet. Create one above — or in chat: “Plan my study for DSA on Friday and DBMS next Monday, 3 hours daily”.
          </p>
        )}
        {plans.map((p) => {
          const days = (p.plan.days as DayPlan[]) ?? [];
          return (
            <div key={p.id} className="card">
              <div className="mb-3 flex items-center justify-between">
                <div>
                  <h2 className="font-semibold text-slate-900">{p.title}</h2>
                  <p className="text-xs text-slate-400">
                    {p.daily_hours}h/day · {days.length} days
                  </p>
                </div>
                <button onClick={() => void remove(p.id)} className="text-slate-300 hover:text-red-500" aria-label="delete plan">
                  <Trash2 size={16} />
                </button>
              </div>
              <div className="max-h-80 space-y-2 overflow-y-auto pr-1">
                {days.map((d) => (
                  <div key={d.day} className="rounded-xl border border-slate-100 bg-slate-50 px-3 py-2">
                    <p className="text-xs font-semibold text-slate-500">
                      Day {d.day} · {new Date(d.date).toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" })}
                    </p>
                    {d.sessions.map((s, i) => (
                      <p key={i} className="text-sm text-slate-700">
                        • {s.subject} → <span className="text-slate-500">{s.topic}</span> ({s.hours}h)
                      </p>
                    ))}
                  </div>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
