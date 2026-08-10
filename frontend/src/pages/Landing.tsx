import { Link } from "react-router-dom";
import {
  ArrowRight,
  Bell,
  Brain,
  CheckSquare,
  FileText,
  MessageSquare,
  Sparkles,
  Trophy,
} from "lucide-react";
import { useHealth } from "../hooks/useHealth";

const FEATURES = [
  {
    icon: MessageSquare,
    title: "One assistant across channels",
    body: "Built with the Caspian SDK — the same AI answers on Telegram, Discord, email and the web dashboard. Same identity, shared memory.",
  },
  {
    icon: Brain,
    title: "Cross-channel memory",
    text: "Tell CampusMate about your Amazon interview on Telegram, then ask on Discord what to prepare tonight — it remembers.",
    body: "",
  },
  {
    icon: CheckSquare,
    title: "Tasks & reminders",
    body: "“Add task: complete OS assignment by next Monday.” It creates the task and can remind you on the channel you choose.",
  },
  {
    icon: FileText,
    title: "Resume & interview prep",
    body: "ATS-scored resume analysis, target-role skills gap, and guided mock interviews with scored answers.",
  },
  {
    icon: Trophy,
    title: "Study plans & career",
    body: "Auto-built study plans from subjects and exam dates, plus role-focused career guidance.",
  },
  {
    icon: Bell,
    title: "Smart Reach notifications",
    body: "Urgent? Send it to every connected channel at once. Casual? One channel is enough.",
  },
];

const CHANNELS = ["Telegram", "Discord", "Email", "Dashboard"];

export default function Landing() {
  const health = useHealth();
  const demo = health?.demo_mode ?? true;

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="sticky top-0 z-10 border-b border-slate-200 bg-white/80 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-2">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-600 text-white">
              <Sparkles size={20} />
            </div>
            <span className="text-lg font-bold text-slate-900">CampusMate AI</span>
          </div>
          <div className="flex items-center gap-3">
            {demo && (
              <span className="chip-brand">Demo mode — runs fully offline</span>
            )}
            <Link to="/login" className="text-sm font-medium text-slate-600 hover:text-slate-900">
              Sign in
            </Link>
            <Link to="/register" className="btn-primary">
              Get started
            </Link>
          </div>
        </div>
      </header>

      <section className="mx-auto max-w-6xl px-6 pb-20 pt-20 text-center">
        <span className="chip-brand">Built with the Caspian SDK</span>
        <h1 className="mx-auto mt-5 max-w-3xl text-4xl font-extrabold leading-tight tracking-tight text-slate-900 sm:text-5xl">
          One AI assistant. <span className="text-brand-600">Every channel you already use.</span>
        </h1>
        <p className="mx-auto mt-5 max-w-2xl text-lg text-slate-500">
          CampusMate plans your study, tracks tasks, sends reminders, analyzes resumes and
          preps you for interviews — then replies wherever you are: Telegram, Discord, email or the dashboard.
        </p>
        <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
          <Link to="/register" className="btn-primary px-6 py-3 text-base">
            Get Started <ArrowRight size={18} />
          </Link>
          <div className="flex flex-wrap items-center justify-center gap-2">
            {CHANNELS.map((c) => (
              <span key={c} className="chip">{c}</span>
            ))}
          </div>
        </div>
      </section>

      <section className="mx-auto grid max-w-6xl gap-6 px-6 pb-20 sm:grid-cols-2 lg:grid-cols-3">
        {FEATURES.map(({ icon: Icon, title, body }) => (
          <div key={title} className="card">
            <div className="mb-3 flex h-11 w-11 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
              <Icon size={22} />
            </div>
            <h3 className="mb-1.5 text-base font-semibold text-slate-900">{title}</h3>
            <p className="text-sm leading-relaxed text-slate-500">{body}</p>
          </div>
        ))}
      </section>

      <section className="border-t border-slate-200 bg-white py-14">
        <div className="mx-auto max-w-4xl px-6 text-center">
          <h2 className="text-2xl font-bold text-slate-900">The demo in 2 minutes</h2>
          <ol className="mt-6 space-y-3 text-left">
            {[
              "Say on Telegram: “I have an Amazon interview tomorrow.”",
              "Open Discord, ask: “What should I prepare tonight?”",
              "It knows — same memory, different channel.",
              "Create tasks, set reminders, analyze your resume, query the college knowledge base.",
            ].map((step, i) => (
              <li key={step} className="flex items-start gap-3 rounded-xl border border-slate-100 bg-slate-50 p-3">
                <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-brand-600 text-xs font-bold text-white">
                  {i + 1}
                </span>
                <span className="text-sm text-slate-700">{step}</span>
              </li>
            ))}
          </ol>
          <Link to="/register" className="btn-primary mt-8 px-6 py-3 text-base">
            Open the dashboard <ArrowRight size={18} />
          </Link>
        </div>
      </section>

      <footer className="border-t border-slate-200 py-8 text-center text-sm text-slate-400">
        CampusMate AI — cross-channel student assistant powered by the Caspian SDK
      </footer>
    </div>
  );
}
