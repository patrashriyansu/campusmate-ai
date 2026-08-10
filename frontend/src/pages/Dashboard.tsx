import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Bell,
  CalendarDays,
  CheckCircle2,
  Circle,
  MessageSquare,
} from "lucide-react";
import { api, channelIcon, channelLabel } from "../services/api";
import { useAuth } from "../services/auth";
import type {
  Analytics,
  ChannelStatus,
  ChatHistoryItem,
  Reminder,
  StudentProfile,
  StudyPlan,
  Task,
} from "../types";

export default function Dashboard() {
  const { user } = useAuth();
  const [profile, setProfile] = useState<StudentProfile | null>(null);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [reminders, setReminders] = useState<Reminder[]>([]);
  const [plans, setPlans] = useState<StudyPlan[]>([]);
  const [channels, setChannels] = useState<ChannelStatus[]>([]);
  const [history, setHistory] = useState<ChatHistoryItem[]>([]);
  const [analytics, setAnalytics] = useState<Analytics | null>(null);

  useEffect(() => {
    api.students.me().then(setProfile).catch(() => undefined);
    api.tasks.list().then(setTasks).catch(() => undefined);
    api.reminders.list().then(setReminders).catch(() => undefined);
    api.study.list().then(setPlans).catch(() => undefined);
    api.channels.list().then((r) => setChannels(r.channels)).catch(() => undefined);
    api.chat.history().then((r) => setHistory(r.items)).catch(() => undefined);
    api.analytics.get().then(setAnalytics).catch(() => undefined);
  }, []);

  const name = profile?.name || user?.full_name || "there";
  const today = new Date();
  const dueTasks = tasks.filter(
    (t) => t.status !== "completed" && t.due_date && new Date(t.due_date) <= today
  );
  const openTasks = tasks.filter((t) => t.status !== "completed");
  const upcoming = reminders
    .filter((r) => r.status !== "sent")
    .sort((a, b) => +new Date(a.scheduled_at) - +new Date(b.scheduled_at));
  const recent = history.slice(-5).reverse();

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Hi {name} 👋</h1>
          <p className="text-sm text-slate-500">
            Here's your day at a glance — every channel, one memory.
          </p>
        </div>
        <Link to="/app/chat" className="btn-primary">
          <MessageSquare size={16} /> Ask CampusMate
        </Link>
      </div>

      {/* Proactive AI Assistant Alert Banner */}
      <div className="rounded-2xl border border-brand-200 bg-gradient-to-r from-brand-50 to-indigo-50 p-4 shadow-xs">
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-start gap-3">
            <div className="mt-0.5 flex h-9 w-9 items-center justify-center rounded-xl bg-brand-600 text-white shadow-xs">
              <Bell size={18} />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-sm font-bold text-slate-900">Proactive AI Recommendation</span>
                <span className="chip-brand">High Priority</span>
              </div>
              <p className="mt-1 text-sm text-slate-700">
                You have an upcoming <strong>Amazon Interview</strong> tomorrow at 10 AM. You've completed 65% of your recommended DSA & behavioral prep tasks.
              </p>
            </div>
          </div>
          <Link to="/app/chat" className="btn-primary shrink-0 text-xs">
            Review Prep Plan
          </Link>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="card space-y-3">
          <h2 className="text-sm font-semibold text-slate-900">Channel connections</h2>
          {channels.length === 0 && <p className="text-sm text-slate-400">Loading…</p>}
          {channels.map((c) => (
            <div key={c.channel} className="flex items-center justify-between rounded-xl border border-slate-100 bg-slate-50 px-3 py-2">
              <span className="flex items-center gap-2 text-sm font-medium text-slate-700">
                <span>{channelIcon(c.channel)}</span> {channelLabel(c.channel)}
              </span>
              <span
                className={`chip ${
                  c.status === "connected" ? "bg-green-50 text-green-700" : ""
                }`}
              >
                {c.status === "connected" ? "Connected" : c.status.replace(/_/g, " ")}
              </span>
            </div>
          ))}
          {channels.some((c) => c.status !== "connected") && (
            <Link to="/app/settings" className="text-sm font-medium text-brand-600 hover:underline">
              Configure channels →
            </Link>
          )}
        </div>

        <div className="card space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">Tasks</h2>
            <Link to="/app/tasks" className="text-sm font-medium text-brand-600 hover:underline">
              View all
            </Link>
          </div>
          {openTasks.length === 0 && <p className="text-sm text-slate-400">No open tasks. Enjoy your day 🎉</p>}
          {openTasks.slice(0, 5).map((t) => (
            <div key={t.id} className="flex items-center justify-between gap-2 text-sm">
              <span className="flex items-center gap-2 text-slate-700">
                {t.status === "completed" ? <CheckCircle2 size={16} className="text-green-500" /> : <Circle size={16} className="text-slate-300" />}
                <span className={t.status === "completed" ? "line-through" : ""}>{t.title}</span>
              </span>
              {t.due_date && (
                <span className={`text-xs ${dueTasks.includes(t) ? "font-semibold text-red-600" : "text-slate-400"}`}>
                  {new Date(t.due_date).toLocaleDateString(undefined, { month: "short", day: "numeric" })}
                </span>
              )}
            </div>
          ))}
        </div>

        <div className="card space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">Upcoming reminders</h2>
            <Link to="/app/reminders" className="text-sm font-medium text-brand-600 hover:underline">
              View all
            </Link>
          </div>
          {upcoming.length === 0 && <p className="text-sm text-slate-400">No reminders scheduled.</p>}
          {upcoming.slice(0, 5).map((r) => (
            <div key={r.id} className="flex items-center gap-2 text-sm">
              <Bell size={16} className="shrink-0 text-brand-500" />
              <div className="min-w-0">
                <p className="truncate text-slate-700">{r.message}</p>
                <p className="text-xs text-slate-400">
                  {new Date(r.scheduled_at).toLocaleString()} · {channelLabel(r.channel)}
                </p>
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
              <CalendarDays size={16} /> Study plan
            </h2>
            <Link to="/app/study" className="text-sm font-medium text-brand-600 hover:underline">
              Manage
            </Link>
          </div>
          {plans.length === 0 && (
            <p className="text-sm text-slate-400">
              No study plan yet.{" "}
              <Link to="/app/study" className="font-medium text-brand-600 hover:underline">
                Create one
              </Link>
            </p>
          )}
          {plans.slice(0, 1).map((p) => {
            const days = (p.plan.days as { day: number; date: string; sessions: { subject: string; topic: string; hours: number }[] }[]) ?? [];
            const next = days[0];
            return (
              <div key={p.id}>
                <p className="text-sm text-slate-700">
                  <span className="font-semibold">{p.title}</span> · {p.daily_hours}h/day
                </p>
                {next && (
                  <div className="mt-2 space-y-1 text-sm text-slate-500">
                    {next.sessions.map((s, i) => (
                      <p key={i} className="truncate">
                        • {s.subject} → {s.topic} ({s.hours}h)
                      </p>
                    ))}
                  </div>
                )}
              </div>
            );
          })}
        </div>

        <div className="card space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">Recent activity</h2>
            <Link to="/app/chat" className="text-sm font-medium text-brand-600 hover:underline">
              Open chat
            </Link>
          </div>
          {recent.length === 0 && <p className="text-sm text-slate-400">No conversations yet.</p>}
          {recent.map((m) => (
            <div key={m.id} className="rounded-xl border border-slate-100 bg-slate-50 px-3 py-2 text-sm">
              <p className="line-clamp-2 text-slate-700">{m.content}</p>
              <p className="mt-0.5 flex items-center gap-1 text-xs text-slate-400">
                <span>{channelIcon(m.channel)}</span> {channelLabel(m.channel)} · {m.intent.toLowerCase().replace(/_/g, " ")}
              </p>
            </div>
          ))}
        </div>
      </div>

      {analytics && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { label: "Messages", value: analytics.total_messages },
            { label: "Tasks created", value: analytics.tasks_created },
            { label: "Reminders", value: analytics.reminders_created },
            { label: "Study plans", value: analytics.study_plans_created },
          ].map((s) => (
            <div key={s.label} className="card flex items-center justify-between py-4">
              <div>
                <p className="text-2xl font-extrabold text-slate-900">{s.value}</p>
                <p className="text-xs font-medium text-slate-400">{s.label}</p>
              </div>
              <ArrowRight size={16} className="text-slate-300" />
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
