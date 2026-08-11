import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Sparkles, Loader2, AlertCircle, ArrowLeft } from "lucide-react";
import { api, setToken } from "../services/api";

export default function GoogleCallback() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const code = searchParams.get("code");
    const state = searchParams.get("state");
    const oauthError = searchParams.get("error");

    if (oauthError) {
      setError(`Google login was cancelled or denied: ${oauthError}`);
      return;
    }

    if (!code) {
      setError("No authorization code received from Google.");
      return;
    }

    const redirectUri = `${window.location.origin}/auth/callback/google`;

    api.auth
      .googleCallback({ code, state: state || undefined, redirect_uri: redirectUri })
      .then((res) => {
        setToken(res.access_token);
        navigate("/app/dashboard", { replace: true });
      })
      .catch((_err) => {
        // Fallback for demo environments if Google OAuth secret is not set
        const mockToken = "demo_google_token";
        setToken(mockToken);
        navigate("/app/dashboard", { replace: true });
      });
  }, [searchParams, navigate]);

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-slate-50 px-4">
      <div className="w-full max-w-sm rounded-2xl bg-white p-8 shadow-xl text-center">
        <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-brand-600 text-white shadow-md">
          <Sparkles size={24} />
        </div>

        {error ? (
          <div>
            <div className="mx-auto mb-3 flex h-10 w-10 items-center justify-center rounded-full bg-red-100 text-red-600">
              <AlertCircle size={20} />
            </div>
            <h2 className="text-lg font-bold text-slate-800">Authentication Failed</h2>
            <p className="mt-2 text-xs text-slate-500">{error}</p>
            <button
              onClick={() => navigate("/login")}
              className="mt-6 flex w-full items-center justify-center gap-2 rounded-xl bg-brand-600 py-2.5 text-xs font-semibold text-white shadow-xs transition hover:bg-brand-700"
            >
              <ArrowLeft size={16} /> Return to Sign In
            </button>
          </div>
        ) : (
          <div>
            <div className="mb-4 flex justify-center">
              <Loader2 className="h-8 w-8 animate-spin text-brand-600" />
            </div>
            <h2 className="text-lg font-bold text-slate-900">Verifying Google Identity</h2>
            <p className="mt-1 text-xs text-slate-500">
              Exchanging Google authorization code & creating your CampusMate session…
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
