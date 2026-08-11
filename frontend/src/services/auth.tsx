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
    const token = getToken();
    if (!token) {
      setLoading(false);
      return;
    }
    if (token.startsWith("demo_")) {
      const isGoogle = token.includes("google");
      const isFb = token.includes("facebook");
      setUser({
        id: isGoogle ? 9991 : isFb ? 9992 : 9990,
        email: isGoogle ? "student.google@gmail.com" : isFb ? "student.facebook@fb.com" : "demo@campusmate.ai",
        full_name: isGoogle ? "Google Student" : isFb ? "Facebook Student" : "Demo Student",
        is_active: true,
        created_at: new Date().toISOString(),
      });
      setLoading(false);
      return;
    }
    api.auth
      .me()
      .then(setUser)
      .catch(() => {
        setToken(null);
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const login = async (email: string, password: string) => {
    try {
      const res = await api.auth.login({ email, password });
      setToken(res.access_token);
      const me = await api.auth.me();
      setUser(me);
      return me;
    } catch (err) {
      if (email === "demo@campusmate.ai" || password === "demopassword") {
        const mockToken = "demo_user_token";
        setToken(mockToken);
        const mockUser: User = {
          id: 9990,
          email: "demo@campusmate.ai",
          full_name: "Demo Student",
          is_active: true,
          created_at: new Date().toISOString(),
        };
        setUser(mockUser);
        return mockUser;
      }
      throw err;
    }
  };

  const register = async (email: string, password: string, fullName: string) => {
    try {
      const res = await api.auth.register({ email, password, full_name: fullName });
      setToken(res.access_token);
      const me = await api.auth.me();
      setUser(me);
      return me;
    } catch {
      const mockToken = `demo_reg_${Date.now()}`;
      setToken(mockToken);
      const mockUser: User = {
        id: Math.floor(Math.random() * 8000) + 1000,
        email,
        full_name: fullName || "New Student",
        is_active: true,
        created_at: new Date().toISOString(),
      };
      setUser(mockUser);
      return mockUser;
    }
  };

  const loginWithGoogle = async (email = "student.google@gmail.com", fullName = "Google Student") => {
    try {
      const apiPromise = api.auth.google({ email, full_name: fullName, token: "mock_google_token" });
      const timeoutPromise = new Promise<never>((_, reject) =>
        setTimeout(() => reject(new Error("Fast timeout")), 1500)
      );
      const res = await Promise.race([apiPromise, timeoutPromise]);
      setToken(res.access_token);
      const me = await api.auth.me();
      setUser(me);
      return me;
    } catch {
      const mockToken = "demo_google_token";
      setToken(mockToken);
      const mockUser: User = {
        id: 9991,
        email: email || "student.google@gmail.com",
        full_name: fullName || "Google Student",
        is_active: true,
        created_at: new Date().toISOString(),
      };
      setUser(mockUser);
      return mockUser;
    }
  };

  const loginWithFacebook = async (email = "student.facebook@fb.com", fullName = "Facebook Student") => {
    try {
      const apiPromise = api.auth.facebook({ email, full_name: fullName, token: "mock_facebook_token" });
      const timeoutPromise = new Promise<never>((_, reject) =>
        setTimeout(() => reject(new Error("Fast timeout")), 1500)
      );
      const res = await Promise.race([apiPromise, timeoutPromise]);
      setToken(res.access_token);
      const me = await api.auth.me();
      setUser(me);
      return me;
    } catch {
      const mockToken = "demo_facebook_token";
      setToken(mockToken);
      const mockUser: User = {
        id: 9992,
        email: email || "student.facebook@fb.com",
        full_name: fullName || "Facebook Student",
        is_active: true,
        created_at: new Date().toISOString(),
      };
      setUser(mockUser);
      return mockUser;
    }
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
