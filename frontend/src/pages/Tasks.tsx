import { useEffect, useState, type FormEvent } from "react";
import { CheckCircle2, Circle, Plus, Trash2 } from "lucide-react";
import { api } from "../services/api";
import type { Task } from "../types";

const PRIORITY_COLOR: Record<string, string> = {
  low: "bg-slate-100 text-slate-600",
  medium: "bg-amber-50 text-amber-700",
  high: "bg-red-50 text-red-700",
};

export default function Tasks() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [title, setTitle] = useState("");
  const [dueDate, setDueDate] = useState("");
  const [priority, setPriority] = useState<"low" | "medium" | "high">("medium");
  const [busy, setBusy] = useState(false);

  const load = () => api.tasks.list().then(setTasks).catch(() => undefined);
  useEffect(() => {
    void load();
  }, []);

  const create = async (e: FormEvent) => {
    e.preventDefault();
    if (!title.trim() || busy) return;
    setBusy(true);
    try {
      await api.tasks.create({
        title: title.trim(),
        due_date: dueDate || null,
        priority,
      });
      setTitle("");
      setDueDate("");
      await load();
    } finally {
      setBusy(false);
    }
  };

  const toggle = async (t: Task) => {
    await api.tasks.update(t.id, {
      status: t.status === "completed" ? "todo" : "completed",
    });
    await load();
  };

  const remove = async (id: number) => {
    await api.tasks.remove(id);
    await load();
  };

  const sortValue = (t: Task) => {
    const order = { high: 0, medium: 1, low: 2 };
    return `${order[t.priority]}${t.due_date ?? ""}`;
  };
  const sorted = [...tasks].sort((a, b) => sortValue(a).localeCompare(sortValue(b)));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Tasks</h1>
        <p className="text-sm text-slate-500">
          Add tasks here — or just ask in chat: “Add task: complete OS assignment by next Monday”.
        </p>
      </div>

      <form onSubmit={create} className="card flex flex-col gap-3 sm:flex-row sm:items-end">
        <div className="flex-1">
          <label className="label">Title</label>
          <input
            className="input"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g. Complete OS assignment"
            required
          />
        </div>
        <div>
          <label className="label">Due date</label>
          <input
            type="date"
            className="input"
            value={dueDate}
            onChange={(e) => setDueDate(e.target.value)}
          />
        </div>
        <div>
          <label className="label">Priority</label>
          <select
            className="input"
            value={priority}
            onChange={(e) => setPriority(e.target.value as "low" | "medium" | "high")}
          >
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
          </select>
        </div>
        <button className="btn-primary" disabled={busy}>
          <Plus size={16} /> Add
        </button>
      </form>

      <div className="card divide-y divide-slate-100 p-0">
        {sorted.length === 0 && (
          <p className="p-6 text-sm text-slate-400">No tasks yet. Add one above.</p>
        )}
        {sorted.map((t) => (
          <div key={t.id} className="flex items-center gap-3 px-5 py-3">
            <button onClick={() => void toggle(t)} aria-label="toggle">
              {t.status === "completed" ? (
                <CheckCircle2 size={20} className="text-green-500" />
              ) : (
                <Circle size={20} className="text-slate-300 hover:text-slate-400" />
              )}
            </button>
            <div className="min-w-0 flex-1">
              <p className={`truncate text-sm text-slate-800 ${t.status === "completed" ? "line-through text-slate-400" : ""}`}>
                {t.title}
              </p>
              <p className="text-xs text-slate-400">
                {t.due_date ? `Due ${new Date(t.due_date).toLocaleDateString()}` : "No due date"} · from {t.source_channel}
              </p>
            </div>
            <span className={`chip ${PRIORITY_COLOR[t.priority]}`}>{t.priority}</span>
            <button onClick={() => void remove(t.id)} className="text-slate-300 hover:text-red-500" aria-label="delete">
              <Trash2 size={16} />
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
