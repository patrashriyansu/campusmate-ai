import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { api, getToken, setToken } from "./api";
import type { User } from "../types";

interface AuthState {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (email: string, password: string, fullName: string) => Promise<User>;
  loginWithGoogle: (email?: string, fullName?: string) => Promise<User>;
  loginWithFacebook: (email?: string, fullName?: string) => Promise<User>;
  logout: () => void;
}

const AuthContext = createContext<AuthState | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!getToken()) {
      setLoading(false);
      return;
    }
    api.auth
      .me()
      .then(setUser)
      .catch(() => setToken(null))
      .finally(() => setLoading(false));
  }, []);

  const login = async (email: string, password: string) => {
    const res = await api.auth.login({ email, password });
    setToken(res.access_token);
    const me = await api.auth.me();
    setUser(me);
    return me;
  };

  const register = async (email: string, password: string, fullName: string) => {
    const res = await api.auth.register({ email, password, full_name: fullName });
    setToken(res.access_token);
    const me = await api.auth.me();
    setUser(me);
    return me;
  };

  const loginWithGoogle = async (email = "student@gmail.com", fullName = "Student User") => {
    const res = await api.auth.google({ email, full_name: fullName });
    setToken(res.access_token);
    const me = await api.auth.me();
    setUser(me);
    return me;
  };

  const loginWithFacebook = async (email = "student@facebook.com", fullName = "Student User") => {
    const res = await api.auth.facebook({ email, full_name: fullName });
    setToken(res.access_token);
    const me = await api.auth.me();
    setUser(me);
    return me;
  };

  const logout = () => {
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{ user, loading, login, register, loginWithGoogle, loginWithFacebook, logout }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
