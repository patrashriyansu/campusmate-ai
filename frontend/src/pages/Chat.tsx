import { useEffect, useRef, useState, type FormEvent } from "react";
import { Send, Sparkles } from "lucide-react";
import { api, channelIcon, channelLabel } from "../services/api";
import type { ChatHistoryItem, ChatMessage } from "../types";

interface Bubble {
  id: number;
  role: "user" | "assistant";
  content: string;
  intent?: string;
  tools?: string[];
  channel?: string;
  sources?: Record<string, unknown>[];
  timestamp?: string;
}

const QUICK_ACTIONS = [
  { label: "📅 Create Study Plan", prompt: "Plan my study for DSA on Friday and DBMS next Monday, 3 hours daily" },
  { label: "📄 Analyze Resume", prompt: "How can I optimize my resume for a Software Engineer role?" },
  { label: "🎯 Prepare for Interview", prompt: "I have an Amazon interview tomorrow. What should I prepare tonight?" },
  { label: "🔔 Add Reminder", prompt: "Remind me tomorrow at 8 PM to practice LeetCode" },
  { label: "📚 Ask College Documents", prompt: "What documents are needed for internship registration?" },
];

const SUGGESTIONS = [
  "I have an Amazon interview tomorrow. What should I prepare tonight?",
  "Plan my study for DSA on Friday and DBMS next Monday, 3 hours daily",
  "Add task: complete OS assignment by next Monday",
  "Remind me tomorrow at 8 PM to practice LeetCode",
  "What documents are needed for internship registration?",
  "Which channels can I reach you on?",
];

export default function Chat() {
  const [input, setInput] = useState("");
  const [bubbles, setBubbles] = useState<Bubble[]>([]);
  const [busy, setBusy] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);
  const idRef = useRef(0);

  const push = (b: Omit<Bubble, "id">) =>
    setBubbles((prev) => [...prev, { ...b, id: ++idRef.current }]);

  useEffect(() => {
    api.chat
      .history()
      .then((r: ChatHistoryResponseLocal) =>
        setBubbles(
          r.items.map((m) => ({
            id: ++idRef.current,
            role: m.role as "user" | "assistant",
            content: m.content,
            channel: m.channel,
            intent: m.intent,
            timestamp: new Date(m.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
          }))
        )
      )
      .catch(() => undefined);
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [bubbles, busy]);

  const send = async (text: string) => {
    const message = text.trim();
    if (!message || busy) return;
    setInput("");
    const now = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    push({ role: "user", content: message, channel: "dashboard", timestamp: now });
    setBusy(true);
    try {
      const res: ChatMessage = await api.chat.send(message, "dashboard");
      push({
        role: "assistant",
        content: res.reply,
        intent: res.intent,
        tools: res.tools_used,
        channel: res.channel,
        sources: res.sources,
        timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      });
    } catch (err) {
      push({
        role: "assistant",
        content: `Error: ${err instanceof Error ? err.message : "request failed"}`,
        timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      });
    } finally {
      setBusy(false);
    }
  };

  const submit = (e: FormEvent) => {
    e.preventDefault();
    void send(input);
  };

  return (
    <div className="flex h-[calc(100vh-6rem)] flex-col space-y-3">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">AI Assistant</h1>
          <p className="text-sm text-slate-500">
            One AI, every channel — ask anything, plan studies, or trigger tools.
          </p>
        </div>
      </div>

      {/* Quick Action Chips Bar */}
      <div className="flex flex-wrap gap-2">
        {QUICK_ACTIONS.map((qa) => (
          <button
            key={qa.label}
            onClick={() => void send(qa.prompt)}
            disabled={busy}
            className="rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 shadow-sm transition hover:border-brand-300 hover:bg-brand-50 hover:text-brand-700"
          >
            {qa.label}
          </button>
        ))}
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto rounded-2xl border border-slate-200 bg-white p-5">
        {bubbles.length === 0 && !busy && (
          <div className="mx-auto max-w-xl py-10 text-center">
            <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
              <Sparkles size={24} />
            </div>
            <h2 className="text-lg font-semibold text-slate-800">What would you like to do today?</h2>
            <p className="mt-1 text-xs text-slate-400">CampusMate is connected across Telegram, Discord, and Email.</p>
            <div className="mt-5 space-y-2">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  onClick={() => void send(s)}
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-left text-sm text-slate-600 transition hover:border-brand-300 hover:bg-brand-50 hover:text-brand-700"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {bubbles.map((b) => (
          <div key={b.id} className={`flex ${b.role === "user" ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[80%] rounded-2xl px-4 py-3 text-sm leading-relaxed shadow-sm ${
                b.role === "user"
                  ? "rounded-br-md bg-brand-600 text-white"
                  : "rounded-bl-md border border-slate-200 bg-slate-50 text-slate-800"
              }`}
            >
              <div className="whitespace-pre-wrap">{b.content}</div>
              {(b.intent || b.tools?.length || b.sources?.length) && (
                <div className="mt-2.5 flex flex-wrap gap-1">
                  {b.intent && (
                    <span className="chip bg-brand-50 font-medium text-brand-700 shadow-xs">
                      ✓ Intent: {b.intent.replace(/_/g, " ")}
                    </span>
                  )}
                  {b.tools?.map((t) => (
                    <span key={t} className="chip bg-white text-slate-700 shadow-xs">
                      ✓ Executed {t.replace(/_/g, " ")}
                    </span>
                  ))}
                  {b.sources?.map((s, i) => (
                    <span key={i} className="chip-brand">📄 {String(s.title ?? `source ${i + 1}`)}</span>
                  ))}
                </div>
              )}
              <div className="mt-1.5 flex items-center justify-between gap-3 text-[11px] opacity-75">
                <span>
                  {b.channel && b.role === "assistant" && (
                    <>via {channelIcon(b.channel)} {channelLabel(b.channel)} {b.intent ? `· ${b.intent.toLowerCase().replace(/_/g, " ")}` : ""}</>
                  )}
                </span>
                {b.timestamp && <span>{b.timestamp}</span>}
              </div>
            </div>
          </div>
        ))}

        {busy && (
          <div className="flex justify-start">
            <div className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-xs text-slate-500">
              <Sparkles size={14} className="animate-spin text-brand-600" />
              <span>CampusMate is thinking…</span>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <form onSubmit={submit} className="flex gap-2">
        <input
          className="input flex-1"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Message CampusMate… (e.g. “Plan my DSA study”, “Add task: review notes”)"
        />
        <button className="btn-primary" disabled={busy || !input.trim()}>
          <Send size={16} />
        </button>
      </form>
    </div>
  );
}

interface ChatHistoryResponseLocal {
  items: ChatHistoryItem[];
  total: number;
}

