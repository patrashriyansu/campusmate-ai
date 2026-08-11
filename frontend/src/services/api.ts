import type {
  Analytics,
  ChannelStatus,
  ChannelsResponse,
  ChatHistoryResponse,
  ChatMessage,
  Document,
  Health,
  InterviewAnswer,
  InterviewSession,
  Notification,
  RagResult,
  Reminder,
  ReminderCreate,
  Resume,
  StudentProfile,
  StudyPlan,
  StudyPlanCreate,
  Task,
  TaskCreate,
} from "../types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "";

const TOKEN_KEY = "campusmate_token";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null): void {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (init.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 15000);

  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, { ...init, headers, signal: controller.signal });
  } catch (err) {
    if (err instanceof Error && err.name === "AbortError") {
      throw new Error("Unable to connect to server. Please try again or check your backend connection.");
    }
    throw err;
  } finally {
    clearTimeout(timeoutId);
  }

  if (!res.ok) {
    let detail = res.statusText;
    if (res.status === 401) {
      detail = "Invalid email or password. Please verify your credentials or create an account.";
    } else if (res.status >= 500) {
      detail = "Unable to connect to CampusMate server. Please ensure the backend server is running.";
    }
    try {
      const body = await res.json();
      if (typeof body === "string") {
        detail = body;
      } else if (body && typeof body.detail === "string") {
        detail = body.detail;
      } else if (body && Array.isArray(body.detail)) {
        detail = body.detail
          .map((e: { msg?: string; loc?: (string | number)[] }) =>
            e.msg ? `${e.msg}${e.loc ? ` (${e.loc.join('.')})` : ''}` : JSON.stringify(e)
          )
          .join("; ");
      } else if (body && typeof body.detail === "object") {
        detail = JSON.stringify(body.detail);
      }
    } catch {
      /* keep formatted detail */
    }
    throw new Error(detail);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

const json = (method: string) => (body?: unknown): RequestInit => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: body === undefined ? undefined : JSON.stringify(body),
});

export const api = {
  health: () => request<Health>("/health"),

  auth: {
    register: (data: { email: string; password: string; full_name?: string }) =>
      request<{ access_token: string; token_type: string }>("/api/auth/register", json("POST")(data)),
    login: (data: { email: string; password: string }) =>
      request<{ access_token: string; token_type: string }>("/api/auth/login", json("POST")(data)),
    google: (data: { email: string; full_name?: string; token?: string }) =>
      request<{ access_token: string; token_type: string }>("/api/auth/google", json("POST")({ ...data, provider: "google" })),
    googleUrl: (redirectUri?: string) =>
      request<{ url: string; state: string }>(`/api/auth/google/url${redirectUri ? `?redirect_uri=${encodeURIComponent(redirectUri)}` : ""}`),
    googleCallback: (data: { code: string; state?: string; redirect_uri?: string }) =>
      request<{ access_token: string; token_type: string; user: import("../types").User }>("/api/auth/google/callback", json("POST")(data)),
    facebook: (data: { email: string; full_name?: string; token?: string }) =>
      request<{ access_token: string; token_type: string }>("/api/auth/facebook", json("POST")({ ...data, provider: "facebook" })),
    me: () => request<import("../types").User>("/api/auth/me"),
    logout: () => request<{ message: string }>("/api/auth/logout", { method: "POST" }),
  },

  students: {
    me: () => request<StudentProfile>("/api/students/me"),
    update: (data: Partial<StudentProfile>) => request<StudentProfile>("/api/students/me", json("PUT")(data)),
  },

  chat: {
    send: (message: string, channel = "dashboard") =>
      request<ChatMessage>("/api/chat", json("POST")({ message, channel })),
    history: () => request<ChatHistoryResponse>("/api/chat/history"),
  },

  tasks: {
    list: () => request<Task[]>("/api/tasks"),
    create: (data: TaskCreate) => request<Task>("/api/tasks", json("POST")(data)),
    update: (id: number, data: Partial<TaskCreate>) => request<Task>(`/api/tasks/${id}`, json("PUT")(data)),
    remove: (id: number) => request<void>(`/api/tasks/${id}`, { method: "DELETE" }),
  },

  study: {
    list: () => request<StudyPlan[]>("/api/study-plans"),
    create: (data: StudyPlanCreate) => request<StudyPlan>("/api/study-plans", json("POST")(data)),
    update: (id: number, data: Partial<StudyPlanCreate>) => request<StudyPlan>(`/api/study-plans/${id}`, json("PUT")(data)),
    remove: (id: number) => request<void>(`/api/study-plans/${id}`, { method: "DELETE" }),
  },

  reminders: {
    list: () => request<Reminder[]>("/api/reminders"),
    create: (data: ReminderCreate) => request<Reminder>("/api/reminders", json("POST")(data)),
    remove: (id: number) => request<void>(`/api/reminders/${id}`, { method: "DELETE" }),
  },

  documents: {
    list: () => request<Document[]>("/api/documents"),
    upload: (file: File) => {
      const form = new FormData();
      form.append("file", file);
      return request<Document>("/api/documents/upload", { method: "POST", body: form });
    },
    query: (query: string) => request<RagResult>("/api/documents/query", json("POST")({ query })),
  },

  resume: {
    analyze: (file: File, target_role = "Software Engineer") => {
      const form = new FormData();
      form.append("file", file);
      form.append("target_role", target_role);
      return request<Resume>("/api/resume/analyze", { method: "POST", body: form });
    },
    latest: () => request<Resume | null>("/api/resume/latest"),
  },

  interview: {
    start: (data: { company?: string; role?: string; experience_level?: string }) =>
      request<InterviewSession>("/api/interview/start", json("POST")(data)),
    answer: (sessionId: number, answer: string) =>
      request<InterviewAnswer>("/api/interview/answer", json("POST")({ session_id: sessionId, answer })),
    active: () => request<InterviewSession | null>("/api/interview/active"),
  },

  channels: {
    list: () => request<ChannelsResponse>("/api/channels"),
    link: (data: { channel: string; external_id: string }) =>
      request<{ status: string; message: string }>("/api/channels/link", json("POST")(data)),
  },

  notifications: {
    smartReach: (data: { message: string; title?: string; priority?: string }) =>
      request<Notification>("/api/notifications/smart-reach", json("POST")(data)),
    list: () => request<Notification[]>("/api/notifications"),
  },

  analytics: {
    get: () => request<Analytics>("/api/analytics"),
  },
};

export function channelIcon(channel: string): string {
  const map: Record<string, string> = {
    telegram: "✈️",
    discord: "🎮",
    email: "✉️",
    dashboard: "🖥️",
    whatsapp: "💬",
  };
  return map[channel.toLowerCase()] ?? "📡";
}

export function channelLabel(channel: string): string {
  const map: Record<string, string> = {
    telegram: "Telegram",
    discord: "Discord",
    email: "Email",
    dashboard: "Dashboard",
    whatsapp: "WhatsApp",
  };
  return map[channel.toLowerCase()] ?? channel;
}

export function isDemoBadge(channel: ChannelStatus): boolean {
  return Boolean(channel.demo_mode);
}
