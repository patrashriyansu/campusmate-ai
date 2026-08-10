export interface User {
  id: number;
  email: string;
  full_name: string;
  is_active: boolean;
  created_at: string;
}

export interface StudentProfile {
  id: number;
  user_id: number;
  name: string;
  email: string;
  college: string;
  course: string;
  semester: number | null;
  graduation_year: number | null;
  skills: string[];
  preferred_learning_style: string;
  target_role: string;
  target_companies: string[];
  coding_platforms: string[];
  interests: string[];
  created_at: string;
  updated_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface ChatMessage {
  reply: string;
  intent: string;
  tools_used: string[];
  channel: string;
  demo_mode: boolean;
  sources: Record<string, unknown>[];
  conversation_id: number | null;
}

export interface ChatHistoryItem {
  id: number;
  role: "user" | "assistant";
  content: string;
  channel: string;
  intent: string;
  created_at: string;
}

export interface ChatHistoryResponse {
  items: ChatHistoryItem[];
  total: number;
}

export interface Task {
  id: number;
  user_id: number;
  title: string;
  description: string;
  due_date: string | null;
  priority: "low" | "medium" | "high";
  status: "todo" | "in_progress" | "completed";
  source_channel: string;
  created_at: string;
  updated_at: string;
}

export interface TaskCreate {
  title: string;
  description?: string;
  due_date?: string | null;
  priority?: "low" | "medium" | "high";
  status?: "todo" | "in_progress" | "completed";
}

export interface StudyPlan {
  id: number;
  user_id: number;
  title: string;
  goal: string;
  daily_hours: number;
  start_date: string | null;
  exam_dates: Record<string, string>;
  plan: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface StudyPlanCreate {
  title?: string;
  goal?: string;
  subjects: string[];
  exam_dates?: Record<string, string>;
  daily_hours?: number;
  start_date?: string | null;
}

export interface Reminder {
  id: number;
  user_id: number;
  task_id: number | null;
  message: string;
  scheduled_at: string;
  channel: string;
  priority: string;
  status: string;
  conversation_id: string | null;
  delivered_at: string | null;
  error: string;
  created_at: string;
}

export interface ReminderCreate {
  message: string;
  scheduled_at: string;
  channel?: string;
  priority?: string;
  task_id?: number | null;
}

export interface Document {
  id: number;
  user_id: number | null;
  title: string;
  filename: string;
  file_type: string;
  created_at: string;
}

export interface RagResult {
  query: string;
  answer: string;
  sources: { title: string; content: string; score: number }[];
  demo_mode: boolean;
}

export interface Resume {
  id: number;
  user_id: number;
  filename: string;
  file_type: string;
  summary: string;
  skills: string[];
  missing_skills: string[];
  ats_score: number;
  analysis: Record<string, unknown>;
  created_at: string;
}

export interface InterviewSession {
  id: number;
  user_id: number;
  company: string;
  role: string;
  experience_level: string;
  status: string;
  question_index: number;
  questions: string[];
  topic_plan: Record<string, unknown>;
  created_at: string;
}

export interface InterviewAnswer {
  question: string;
  answer: string;
  score: number;
  feedback: string;
  improvement: string;
  next_question: string | null;
  session_status: string;
  question_index: number;
}

export interface ChannelStatus {
  channel: string;
  status: string;
  detail: string;
  demo_mode: boolean;
}

export interface ChannelsResponse {
  demo_mode: boolean;
  channels: ChannelStatus[];
}

export interface Notification {
  id: number;
  user_id: number;
  title: string;
  message: string;
  priority: string;
  channels: string[];
  status: string;
  sent_at: string | null;
  created_at: string;
}

export interface Analytics {
  total_conversations: number;
  total_messages: number;
  active_students: number;
  tasks_created: number;
  tasks_completed: number;
  reminders_created: number;
  reminders_sent: number;
  study_plans_created: number;
  ai_requests: number;
  avg_response_seconds: number | null;
  messages_by_channel: Record<string, number>;
  tasks_by_status: Record<string, number>;
  messages_last_7_days: { date: string; count: number }[];
}

export interface Health {
  status: string;
  app: string;
  demo_mode: boolean;
  llm_connected: boolean;
  caspian_connected: boolean;
  database: string;
  version: string;
}
