import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Sparkles, Check, User, ShieldCheck, X } from "lucide-react";
import { useAuth } from "../services/auth";

export default function Register() {
  const { register, loginWithGoogle, loginWithFacebook, login } = useAuth();
  const navigate = useNavigate();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // Social Modal state
  const [activeModal, setActiveModal] = useState<"google" | "facebook" | null>(null);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      await register(email.trim(), password, fullName.trim());
      navigate("/app/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed");
    } finally {
      setBusy(false);
    }
  };

  const handleQuickDemo = async () => {
    setError(null);
    setBusy(true);
    try {
      await login("demo@campusmate.ai", "demopassword");
      navigate("/app/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Demo sign-in failed");
    } finally {
      setBusy(false);
    }
  };

  const selectSocialAccount = async (provider: "google" | "facebook", selectedEmail: string, selectedName: string) => {
    setActiveModal(null);
    setError(null);
    setBusy(true);
    try {
      if (provider === "google") {
        await loginWithGoogle(selectedEmail, selectedName);
      } else {
        await loginWithFacebook(selectedEmail, selectedName);
      }
      navigate("/app/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : `${provider} sign-up failed`);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 px-4 py-8">
      <div className="w-full max-w-md">
        <Link to="/" className="mb-6 flex items-center justify-center gap-2">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-600 text-white shadow-md">
            <Sparkles size={22} />
          </div>
          <span className="text-xl font-bold text-slate-900">CampusMate AI</span>
        </Link>
        <div className="card shadow-lg border border-slate-200/80">
          <h1 className="text-xl font-bold text-slate-900">Create your account</h1>
          <p className="mt-1 text-sm text-slate-500">
            Join thousands of students organizing campus life with AI.
          </p>

          {/* Quick Demo Instant Login Button */}
          <button
            type="button"
            onClick={() => void handleQuickDemo()}
            disabled={busy}
            className="mt-4 flex w-full items-center justify-between rounded-xl border border-brand-300 bg-gradient-to-r from-brand-50 to-indigo-50 px-4 py-3 text-left transition hover:border-brand-400 hover:shadow-sm"
          >
            <div className="flex items-center gap-3">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-white">
                <Sparkles size={18} />
              </div>
              <div>
                <p className="text-xs font-bold text-brand-900">Instant Demo Sign-In</p>
                <p className="text-[11px] text-brand-600">Skip registration and enter immediately</p>
              </div>
            </div>
            <span className="rounded-lg bg-brand-600 px-2.5 py-1 text-xs font-semibold text-white">
              {busy ? "Entering…" : "One-Click Demo →"}
            </span>
          </button>

          {error && (
            <p className="mt-4 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>
          )}

          {/* Social Sign-Up Buttons */}
          <div className="mt-5 space-y-2.5">
            <button
              type="button"
              onClick={() => setActiveModal("google")}
              disabled={busy}
              className="flex w-full items-center justify-center gap-3 rounded-xl border border-slate-300 bg-white py-2.5 text-sm font-semibold text-slate-700 shadow-xs transition hover:bg-slate-50 hover:border-slate-400"
            >
              <svg className="h-5 w-5" viewBox="0 0 24 24">
                <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" />
                <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
                <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z" />
                <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z" />
              </svg>
              Sign up with Google
            </button>

            <button
              type="button"
              onClick={() => setActiveModal("facebook")}
              disabled={busy}
              className="flex w-full items-center justify-center gap-3 rounded-xl border border-slate-300 bg-[#1877F2] py-2.5 text-sm font-semibold text-white shadow-xs transition hover:bg-[#166FE5]"
            >
              <svg className="h-5 w-5 fill-current" viewBox="0 0 24 24">
                <path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z" />
              </svg>
              Sign up with Facebook
            </button>
          </div>

          <div className="relative my-5 flex items-center justify-center">
            <div className="w-full border-t border-slate-200" />
            <span className="absolute bg-white px-3 text-xs text-slate-400">or register with email</span>
          </div>

          <form onSubmit={submit} className="space-y-4">
            <div>
              <label className="label" htmlFor="name">Full name</label>
              <input
                id="name"
                className="input"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Rahul Sharma"
              />
            </div>
            <div>
              <label className="label" htmlFor="email">Email</label>
              <input
                id="email"
                type="email"
                required
                className="input"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@campusmate.ai"
              />
            </div>
            <div>
              <label className="label" htmlFor="password">Password</label>
              <input
                id="password"
                type="password"
                required
                minLength={8}
                className="input"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
              />
            </div>
            <button className="btn-primary w-full" disabled={busy}>
              {busy ? "Creating account…" : "Create account"}
            </button>
          </form>
          <p className="mt-5 text-center text-sm text-slate-500">
            Already registered?{" "}
            <Link to="/login" className="font-semibold text-brand-600 hover:underline">
              Sign in
            </Link>
          </p>
        </div>
      </div>

      {/* Google Account Selector Modal */}
      {activeModal === "google" && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
          <div className="w-full max-w-sm rounded-2xl bg-white p-6 shadow-2xl animate-in fade-in zoom-in-95">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <svg className="h-6 w-6" viewBox="0 0 24 24">
                  <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" />
                  <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
                  <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z" />
                  <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z" />
                </svg>
                <span className="text-sm font-semibold text-slate-800">Sign up with Google</span>
              </div>
              <button onClick={() => setActiveModal(null)} className="text-slate-400 hover:text-slate-600">
                <X size={18} />
              </button>
            </div>
            <p className="mt-3 text-xs text-slate-500">Choose an account to continue to CampusMate AI</p>

            <div className="mt-4 space-y-2">
              {/* Guest Student Option (For Unknown Visitors) */}
              <button
                onClick={() => void selectSocialAccount("google", "guest.student@gmail.com", "Guest Student")}
                className="flex w-full items-center gap-3 rounded-xl border border-brand-200 bg-brand-50/50 p-3 text-left transition hover:bg-brand-50 hover:border-brand-300"
              >
                <div className="flex h-9 w-9 items-center justify-center rounded-full bg-brand-600 text-sm font-bold text-white">
                  G
                </div>
                <div className="flex-1 overflow-hidden">
                  <p className="text-xs font-bold text-brand-900">Guest Student (Unknown Visitor)</p>
                  <p className="truncate text-[11px] text-brand-600">guest.student@gmail.com</p>
                </div>
                <ShieldCheck size={16} className="text-brand-600" />
              </button>

              {/* Shriyansu Patra Option */}
              <button
                onClick={() => void selectSocialAccount("google", "patrashriyansu@gmail.com", "Shriyansu Patra")}
                className="flex w-full items-center gap-3 rounded-xl border border-slate-200 p-3 text-left transition hover:bg-slate-50"
              >
                <div className="flex h-9 w-9 items-center justify-center rounded-full bg-indigo-600 text-sm font-bold text-white">
                  S
                </div>
                <div className="flex-1 overflow-hidden">
                  <p className="text-xs font-semibold text-slate-800">Shriyansu Patra</p>
                  <p className="truncate text-[11px] text-slate-500">patrashriyansu@gmail.com</p>
                </div>
              </button>

              {/* Custom Google Account Option */}
              <button
                onClick={() => void selectSocialAccount("google", email.trim() || "new.user@gmail.com", fullName.trim() || "Google Student")}
                className="flex w-full items-center gap-3 rounded-xl border border-dashed border-slate-300 p-3 text-left transition hover:bg-slate-50"
              >
                <div className="flex h-9 w-9 items-center justify-center rounded-full bg-slate-200 text-slate-600">
                  +
                </div>
                <div className="flex-1 overflow-hidden">
                  <p className="text-xs font-semibold text-slate-700">Use another Google account</p>
                  <p className="truncate text-[11px] text-slate-400">
                    {email ? email : "Click to sign up with your email"}
                  </p>
                </div>
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Facebook Account Selector Modal */}
      {activeModal === "facebook" && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
          <div className="w-full max-w-sm rounded-2xl bg-white p-6 shadow-2xl animate-in fade-in zoom-in-95">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <svg className="h-6 w-6 fill-[#1877F2]" viewBox="0 0 24 24">
                  <path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z" />
                </svg>
                <span className="text-sm font-semibold text-slate-800">Continue with Facebook</span>
              </div>
              <button onClick={() => setActiveModal(null)} className="text-slate-400 hover:text-slate-600">
                <X size={18} />
              </button>
            </div>
            <p className="mt-3 text-xs text-slate-500">Sign up to CampusMate AI with Facebook</p>

            <div className="mt-4 space-y-2">
              <button
                onClick={() => void selectSocialAccount("facebook", "guest.facebook@fb.com", "Guest Facebook User")}
                className="flex w-full items-center justify-between rounded-xl bg-[#1877F2] p-3 text-white transition hover:bg-[#166FE5]"
              >
                <div className="flex items-center gap-3">
                  <User size={20} />
                  <div className="text-left">
                    <p className="text-xs font-bold">Continue as Guest User</p>
                    <p className="text-[10px] opacity-80">guest.facebook@fb.com</p>
                  </div>
                </div>
                <Check size={18} />
              </button>

              <button
                onClick={() => void selectSocialAccount("facebook", "patrashriyansu@gmail.com", "Shriyansu Patra")}
                className="flex w-full items-center justify-between rounded-xl border border-slate-200 p-3 text-slate-700 transition hover:bg-slate-50"
              >
                <div className="flex items-center gap-3">
                  <User size={20} className="text-slate-400" />
                  <div className="text-left">
                    <p className="text-xs font-semibold">Shriyansu Patra</p>
                    <p className="text-[10px] text-slate-400">patrashriyansu@gmail.com</p>
                  </div>
                </div>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
