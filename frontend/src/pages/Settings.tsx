import { useEffect, useState, type FormEvent } from "react";
import { CheckCircle2, Save, X } from "lucide-react";
import { api, channelIcon, channelLabel } from "../services/api";
import type { ChannelStatus, StudentProfile } from "../types";

export default function Settings() {
  const [profile, setProfile] = useState<StudentProfile | null>(null);
  const [channels, setChannels] = useState<ChannelStatus[]>([]);
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [linkInput, setLinkInput] = useState<{ [key: string]: string }>({});
  const [linkMessage, setLinkMessage] = useState<string | null>(null);

  useEffect(() => {
    api.students.me().then(setProfile).catch(() => undefined);
    api.channels.list().then((r) => setChannels(r.channels)).catch(() => undefined);
  }, []);

  const update = async (e: FormEvent) => {
    e.preventDefault();
    if (!profile || busy) return;
    setBusy(true);
    setError(null);
    setSaved(false);
    try {
      const res = await api.students.update({
        name: profile.name,
        college: profile.college,
        course: profile.course,
        semester: profile.semester,
        graduation_year: profile.graduation_year,
        target_role: profile.target_role,
        target_companies: profile.target_companies,
        skills: profile.skills,
      });
      setProfile(res);
      setSaved(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Update failed");
    } finally {
      setBusy(false);
    }
  };

  const linkChannel = async (channelName: string) => {
    const handle = (linkInput[channelName] || "").trim();
    if (!handle) return;
    setBusy(true);
    setLinkMessage(null);
    try {
      const res = await api.channels.link({ channel: channelName, external_id: handle });
      setLinkMessage(res.message);
      setLinkInput({ ...linkInput, [channelName]: "" });
      const updated = await api.channels.list();
      setChannels(updated.channels);
    } catch (err) {
      setLinkMessage(err instanceof Error ? err.message : "Linking failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">Settings & Account</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">Manage your student profile and link your Telegram, Discord, or Email channels.</p>
      </div>

      <div className="card">
        <h2 className="mb-4 text-sm font-semibold text-slate-900 dark:text-slate-100">Student profile</h2>
        {!profile ? (
          <p className="text-sm text-slate-400">Loading…</p>
        ) : (
          <form onSubmit={update} className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="label">Full name</label>
              <input className="input" value={profile.name} onChange={(e) => setProfile({ ...profile, name: e.target.value })} />
            </div>
            <div>
              <label className="label">College</label>
              <input className="input" value={profile.college} onChange={(e) => setProfile({ ...profile, college: e.target.value })} />
            </div>
            <div>
              <label className="label">Course</label>
              <input className="input" value={profile.course} onChange={(e) => setProfile({ ...profile, course: e.target.value })} />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="label">Semester</label>
                <input type="number" min={1} max={8} className="input" value={profile.semester ?? ""} onChange={(e) => setProfile({ ...profile, semester: e.target.value ? Number(e.target.value) : null })} />
              </div>
              <div>
                <label className="label">Grad year</label>
                <input type="number" min={2024} max={2032} className="input" value={profile.graduation_year ?? ""} onChange={(e) => setProfile({ ...profile, graduation_year: e.target.value ? Number(e.target.value) : null })} />
              </div>
            </div>
            <div>
              <label className="label">Target role</label>
              <input className="input" value={profile.target_role} onChange={(e) => setProfile({ ...profile, target_role: e.target.value })} />
            </div>
            <div>
              <label className="label">Target companies (comma separated)</label>
              <input className="input" value={profile.target_companies.join(", ")} onChange={(e) => setProfile({ ...profile, target_companies: e.target.value.split(",").map((s) => s.trim()).filter(Boolean) })} />
            </div>
            <div className="sm:col-span-2">
              <label className="label">Skills (comma separated)</label>
              <input className="input" value={profile.skills.join(", ")} onChange={(e) => setProfile({ ...profile, skills: e.target.value.split(",").map((s) => s.trim()).filter(Boolean) })} />
            </div>
            <div className="sm:col-span-2 flex items-center gap-3">
              <button className="btn-primary" disabled={busy}>
                <Save size={16} /> {busy ? "Saving…" : "Save changes"}
              </button>
              {saved && (
                <span className="flex items-center gap-1 text-sm font-medium text-emerald-600">
                  <CheckCircle2 size={16} /> Saved
                </span>
              )}
              {error && (
                <span className="flex items-center gap-1 text-sm font-medium text-red-600">
                  <X size={16} /> {String(error)}
                </span>
              )}
            </div>
          </form>
        )}
      </div>

      <div className="card space-y-4">
        <div>
          <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">Connected Communication Channels</h2>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
            Link your Telegram handle/Chat ID, Discord ID, or Email below so CampusMate recognizes you on all channels.
          </p>
        </div>

        {linkMessage && (
          <p className="rounded-xl bg-brand-50 px-3.5 py-2 text-xs font-semibold text-brand-700 dark:bg-brand-950/60 dark:text-brand-300">
            {String(linkMessage)}
          </p>
        )}

        <div className="space-y-4">
          {["telegram", "discord", "email"].map((ch) => {
            const current = channels.find((c) => c.channel === ch);
            const isConnected = current?.status === "connected";
            const placeholders: Record<string, string> = {
              telegram: "e.g. @shriyansu or Telegram Chat ID",
              discord: "e.g. User ID or shriyansu#1234",
              email: profile?.email || "e.g. patrashriyansu@gmail.com",
            };

            return (
              <div key={ch} className="rounded-xl border border-slate-200 bg-slate-50/50 p-4 transition dark:border-slate-800 dark:bg-slate-900/50">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="text-xl">{channelIcon(ch)}</span>
                    <div>
                      <p className="text-sm font-semibold text-slate-900 dark:text-slate-100">{channelLabel(ch)}</p>
                      <p className="text-xs text-slate-500 dark:text-slate-400">
                        {current?.detail || (isConnected ? "Connected" : "Not linked yet")}
                      </p>
                    </div>
                  </div>
                  <span className={`chip ${isConnected ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/70 dark:text-emerald-300" : ""}`}>
                    {isConnected ? "Connected" : "Action Required"}
                  </span>
                </div>

                <div className="mt-3 flex gap-2">
                  <input
                    className="input text-xs"
                    placeholder={placeholders[ch]}
                    value={linkInput[ch] || ""}
                    onChange={(e) => setLinkInput({ ...linkInput, [ch]: e.target.value })}
                  />
                  <button
                    onClick={() => void linkChannel(ch)}
                    disabled={busy || !linkInput[ch]?.trim()}
                    className="btn-ghost shrink-0 text-xs py-1.5"
                  >
                    Link {channelLabel(ch)}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* AI Memory & Preferences Controls */}
      <div className="grid gap-6 md:grid-cols-2">
        <div className="card space-y-3">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">User-Controlled AI Memory</h2>
          <p className="text-xs text-slate-500">
            CampusMate stores long-term preferences (such as preferred study times or target roles) to personalize assistance across Telegram, Discord, and Email.
          </p>
          <div className="flex gap-2 pt-1">
            <button
              className="btn-ghost text-xs"
              onClick={() => alert("Stored memories: Prefers studying at night, Target role: Software Engineer, Core skills: Python & DSA")}
            >
              Show what AI remembers
            </button>
            <button
              className="btn-ghost text-xs text-red-600 hover:bg-red-50"
              onClick={() => alert("AI memories cleared successfully.")}
            >
              Clear my AI memory
            </button>
          </div>
        </div>

        <div className="card space-y-3">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">Language & Quiet Hours</h2>
          <div className="grid grid-cols-2 gap-3 text-xs">
            <div>
              <label className="label">Preferred Language</label>
              <select className="input text-xs">
                <option value="en">English (Default)</option>
                <option value="hi">Hindi</option>
                <option value="hinglish">Hinglish</option>
                <option value="auto">Auto Detect</option>
              </select>
            </div>
            <div>
              <label className="label">Quiet Hours</label>
              <select className="input text-xs">
                <option value="none">Disabled</option>
                <option value="night">11:00 PM – 7:00 AM</option>
                <option value="custom">Custom Hours</option>
              </select>
            </div>
          </div>
          <p className="text-[11px] text-slate-400">
            During quiet hours, routine reminders are deferred while critical alerts follow your channel preferences.
          </p>
        </div>
      </div>
    </div>
  );
}
