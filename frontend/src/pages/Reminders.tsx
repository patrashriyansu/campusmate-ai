import { useEffect, useState, type FormEvent } from "react";
import { Bell, Trash2 } from "lucide-react";
import { api, channelLabel } from "../services/api";
import type { Reminder } from "../types";

export default function Reminders() {
  const [reminders, setReminders] = useState<Reminder[]>([]);
  const [message, setMessage] = useState("");
  const [when, setWhen] = useState("");
  const [channel, setChannel] = useState("telegram");
  const [busy, setBusy] = useState(false);

  const load = () => api.reminders.list().then(setReminders).catch(() => undefined);
  useEffect(() => {
    void load();
  }, []);

  const create = async (e: FormEvent) => {
    e.preventDefault();
    if (!message.trim() || !when || busy) return;
    setBusy(true);
    try {
      await api.reminders.create({
        message: message.trim(),
        scheduled_at: new Date(when).toISOString(),
        channel,
      });
      setMessage("");
      setWhen("");
      await load();
    } finally {
      setBusy(false);
    }
  };

  const remove = async (id: number) => {
    await api.reminders.remove(id);
    await load();
  };

  const [smartStatus, setSmartStatus] = useState<string | null>(null);

  const testSmartReach = async (priority: "low" | "high" | "formal") => {
    setBusy(true);
    setSmartStatus(null);
    try {
      const messages = {
        low: "Your study session for DSA starts tomorrow.",
        high: "URGENT: Your Amazon Software Engineer interview starts in 1 hour!",
        formal: "Official Internship Registration Document Checklist and NOC guidelines.",
      };
      const res = await api.notifications.smartReach({
        message: messages[priority],
        title: `Smart Reach [${priority.toUpperCase()}]`,
        priority,
      });
      setSmartStatus(`Dispatched via ${(res.channels || []).join(", ") || "channel"} (${res.status})`);
      await load();
    } catch (err) {
      setSmartStatus(err instanceof Error ? err.message : "Dispatch failed");
    } finally {
      setBusy(false);
    }
  };

  const sorted = [...reminders].sort((a, b) => +new Date(a.scheduled_at) - +new Date(b.scheduled_at));

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Reminders & Smart Reach</h1>
          <p className="text-sm text-slate-500">
            Schedule natural language reminders or trigger Smart Reach multi-channel notifications.
          </p>
        </div>
      </div>

      <div className="card space-y-3">
        <h2 className="text-sm font-semibold text-slate-900">Test Smart Reach Channel Selection</h2>
        <p className="text-xs text-slate-500">
          Smart Reach analyzes priority and picks the right channel: Low $\to$ Telegram, High $\to$ Telegram + Email, Formal $\to$ Email.
        </p>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => void testSmartReach("low")}
            disabled={busy}
            className="rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-100"
          >
            ✈️ Test Low Priority (Telegram)
          </button>
          <button
            onClick={() => void testSmartReach("high")}
            disabled={busy}
            className="rounded-xl border border-red-200 bg-red-50 px-3.5 py-2 text-xs font-semibold text-red-700 transition hover:bg-red-100"
          >
            🔥 Test High Priority (Telegram + Email)
          </button>
          <button
            onClick={() => void testSmartReach("formal")}
            disabled={busy}
            className="rounded-xl border border-brand-200 bg-brand-50 px-3.5 py-2 text-xs font-semibold text-brand-700 transition hover:bg-brand-100"
          >
            📧 Test Formal Priority (Email)
          </button>
        </div>
        {smartStatus && (
          <p className="rounded-xl bg-brand-50 px-3 py-2 text-xs font-semibold text-brand-700">{smartStatus}</p>
        )}
      </div>

      <form onSubmit={create} className="card grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="sm:col-span-2">
          <label className="label">Message</label>
          <input className="input" value={message} onChange={(e) => setMessage(e.target.value)} placeholder="e.g. Submit DBMS report" required />
        </div>
        <div>
          <label className="label">When</label>
          <input type="datetime-local" className="input" value={when} onChange={(e) => setWhen(e.target.value)} required />
        </div>
        <div>
          <label className="label">Channel</label>
          <select className="input" value={channel} onChange={(e) => setChannel(e.target.value)}>
            <option value="telegram">Telegram</option>
            <option value="discord">Discord</option>
            <option value="email">Email</option>
            <option value="dashboard">Dashboard</option>
          </select>
        </div>
        <div className="sm:col-span-2 lg:col-span-4">
          <button className="btn-primary" disabled={busy}>
            <Bell size={16} /> Schedule reminder
          </button>
        </div>
      </form>

      <div className="card divide-y divide-slate-100 p-0">
        {sorted.length === 0 && <p className="p-6 text-sm text-slate-400">No reminders scheduled.</p>}
        {sorted.map((r) => (
          <div key={r.id} className="flex items-center gap-3 px-5 py-3">
            <Bell size={18} className="shrink-0 text-brand-500" />
            <div className="min-w-0 flex-1">
              <p className={`truncate text-sm text-slate-800 ${r.status === "sent" ? "text-slate-400" : ""}`}>{r.message}</p>
              <p className="text-xs text-slate-400">
                {new Date(r.scheduled_at).toLocaleString()} · {channelLabel(r.channel)}
                {r.status === "sent" ? " · sent" : r.status === "error" ? ` · error: ${r.error}` : ""}
              </p>
            </div>
            <span className="chip">{r.priority}</span>
            <button onClick={() => void remove(r.id)} className="text-slate-300 hover:text-red-500" aria-label="delete reminder">
              <Trash2 size={16} />
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}

