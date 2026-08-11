import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Sparkles, Loader2 } from "lucide-react";
import { api } from "../services/api";
import { useAuth } from "../services/auth";

export default function Register() {
  const { register, loginWithGoogle, loginWithFacebook } = useAuth();
  const navigate = useNavigate();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busyProvider, setBusyProvider] = useState<"form" | "google" | "facebook" | null>(null);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setBusyProvider("form");
    try {
      await register(email.trim(), password, fullName.trim());
      navigate("/app/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed");
    } finally {
      setBusyProvider(null);
    }
  };

  const handleGoogle = async () => {
    setError(null);
    setBusyProvider("google");
    try {
      const redirectUri = `${window.location.origin}/auth/callback/google`;
      const res = await api.auth.googleUrl(redirectUri);
      if (res.url && !res.url.includes("MOCK_GOOGLE_CLIENT_ID")) {
        sessionStorage.setItem("google_oauth_state", res.state);
        window.location.href = res.url;
        return;
      }
      await loginWithGoogle(email.trim() || undefined, fullName.trim() || undefined);
      navigate("/app/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Google sign-up failed");
    } finally {
      setBusyProvider(null);
    }
  };

  const handleFacebook = async () => {
    setError(null);
    setBusyProvider("facebook");
    try {
      await loginWithFacebook(email.trim() || undefined, fullName.trim() || undefined);
      navigate("/app/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Facebook sign-up failed");
    } finally {
      setBusyProvider(null);
    }
  };

  const isBusy = busyProvider !== null;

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
          <p className="mt-1 text-sm text-slate-500">Join thousands of students organizing campus life with AI.</p>

          {error && (
            <p className="mt-4 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>
          )}

          {/* Professional Social Sign-Up Buttons */}
          <div className="mt-6 space-y-3">
            <button
              type="button"
              onClick={() => void handleGoogle()}
              disabled={isBusy}
              className="flex w-full items-center justify-center gap-3 rounded-xl border border-slate-300 bg-white py-2.5 px-4 text-sm font-semibold text-slate-700 shadow-xs transition hover:bg-slate-50 hover:border-slate-400 active:scale-[0.99] disabled:opacity-70"
            >
              {busyProvider === "google" ? (
                <Loader2 className="h-5 w-5 animate-spin text-brand-600" />
              ) : (
                <svg className="h-5 w-5" viewBox="0 0 24 24">
                  <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" />
                  <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
                  <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z" />
                  <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z" />
                </svg>
              )}
              {busyProvider === "google" ? "Connecting to Google…" : "Sign up with Google"}
            </button>

            <button
              type="button"
              onClick={() => void handleFacebook()}
              disabled={isBusy}
              className="flex w-full items-center justify-center gap-3 rounded-xl border border-slate-300 bg-[#1877F2] py-2.5 px-4 text-sm font-semibold text-white shadow-xs transition hover:bg-[#166FE5] active:scale-[0.99] disabled:opacity-70"
            >
              {busyProvider === "facebook" ? (
                <Loader2 className="h-5 w-5 animate-spin text-white" />
              ) : (
                <svg className="h-5 w-5 fill-current" viewBox="0 0 24 24">
                  <path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z" />
                </svg>
              )}
              {busyProvider === "facebook" ? "Connecting to Facebook…" : "Sign up with Facebook"}
            </button>
          </div>

          <div className="relative my-6 flex items-center justify-center">
            <div className="w-full border-t border-slate-200" />
            <span className="absolute bg-white px-3 text-xs uppercase tracking-wider text-slate-400 font-medium">or email</span>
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
              <label className="label" htmlFor="email">Email address</label>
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
            <button className="btn-primary w-full py-2.5 font-semibold" disabled={isBusy}>
              {busyProvider === "form" ? "Creating account…" : "Create account"}
            </button>
          </form>

          <p className="mt-6 text-center text-sm text-slate-500">
            Already registered?{" "}
            <Link to="/login" className="font-semibold text-brand-600 hover:underline">
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
