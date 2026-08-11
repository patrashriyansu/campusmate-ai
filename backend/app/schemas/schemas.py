"""Pydantic schemas for request/response validation."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(default="", max_length=120)

    @field_validator("password")
    @classmethod
    def _password_has_letters_and_digits(cls, v: str) -> str:
        if not any(c.isalpha() for c in v) or not any(c.isdigit() for c in v):
            raise ValueError("password must contain at least one letter and one digit")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class SocialLoginRequest(BaseModel):
    provider: str = Field(pattern="^(google|facebook)$")
    token: str = Field(default="mock_token", min_length=1)
    email: EmailStr
    full_name: str = Field(default="", max_length=120)
    avatar_url: str | None = None


class GoogleAuthUrlResponse(BaseModel):
    url: str
    state: str


class GoogleAuthCallbackRequest(BaseModel):
    code: str
    state: str | None = None
    redirect_uri: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserOut"


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    google_id: str | None = None
    avatar_url: str | None = None
    auth_provider: str = "local"
    is_active: bool
    created_at: datetime


class StudentProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    name: str
    email: str
    college: str
    course: str
    semester: int | None
    graduation_year: int | None
    skills: list[str]
    preferred_learning_style: str
    target_role: str
    target_companies: list[str]
    coding_platforms: list[str]
    interests: list[str]
    created_at: datetime
    updated_at: datetime


class StudentProfileUpdate(BaseModel):
    name: str | None = None
    email: str | None = None
    college: str | None = None
    course: str | None = None
    semester: int | None = None
    graduation_year: int | None = None
    skills: list[str] | None = None
    preferred_learning_style: str | None = None
    target_role: str | None = None
    target_companies: list[str] | None = None
    coding_platforms: list[str] | None = None
    interests: list[str] | None = None


# ---------------------------------------------------------------------------
# Chat
# ---------------------------------------------------------------------------


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    channel: str = Field(default="dashboard", max_length=40)


class ChatResponse(BaseModel):
    reply: str
    intent: str
    tools_used: list[str]
    channel: str
    demo_mode: bool
    sources: list[dict] = Field(default_factory=list)
    conversation_id: int | None = None


class ChatHistoryItem(BaseModel):
    id: int
    role: str
    content: str
    channel: str
    intent: str
    created_at: datetime


class ChatHistoryResponse(BaseModel):
    items: list[ChatHistoryItem]
    total: int


# ---------------------------------------------------------------------------
# Tasks
# ---------------------------------------------------------------------------


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)
    due_date: date | None = None
    priority: str = Field(default="medium", pattern="^(low|medium|high)$")
    status: str = Field(default="todo", pattern="^(todo|in_progress|completed)$")


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    due_date: date | None = None
    priority: str | None = Field(default=None, pattern="^(low|medium|high)$")
    status: str | None = Field(default=None, pattern="^(todo|in_progress|completed)$")


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    description: str
    due_date: date | None
    priority: str
    status: str
    source_channel: str
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Study plans
# ---------------------------------------------------------------------------


class StudyPlanCreate(BaseModel):
    title: str = Field(default="Study Plan", max_length=200)
    goal: str = Field(default="", max_length=2000)
    subjects: list[str] = Field(min_length=1, max_length=30)
    exam_dates: dict[str, date] = Field(default_factory=dict)
    daily_hours: float = Field(default=3.0, gt=0, le=24)
    start_date: date | None = None


class StudyPlanUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=200)
    goal: str | None = Field(default=None, max_length=2000)
    daily_hours: float | None = Field(default=None, gt=0, le=24)
    start_date: date | None = None
    exam_dates: dict[str, date] | None = None
    plan: dict | None = None


class StudyPlanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    goal: str
    daily_hours: float
    start_date: date | None
    exam_dates: dict
    plan: dict
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Reminders
# ---------------------------------------------------------------------------


class ReminderCreate(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    scheduled_at: datetime
    channel: str = Field(default="telegram", pattern="^(telegram|discord|email|dashboard)$")
    priority: str = Field(default="medium", pattern="^(low|medium|high)$")
    task_id: int | None = None


class ReminderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    task_id: int | None
    message: str
    scheduled_at: datetime
    channel: str
    priority: str
    status: str
    conversation_id: str | None
    delivered_at: datetime | None
    error: str
    created_at: datetime


# ---------------------------------------------------------------------------
# Documents / RAG
# ---------------------------------------------------------------------------


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int | None
    title: str
    filename: str
    file_type: str
    created_at: datetime


class RagResult(BaseModel):
    query: str
    answer: str
    sources: list[dict]
    demo_mode: bool


class RagQueryRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)


# ---------------------------------------------------------------------------
# Resume
# ---------------------------------------------------------------------------


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    filename: str
    file_type: str
    summary: str
    skills: list[str]
    missing_skills: list[str]
    ats_score: int
    analysis: dict
    created_at: datetime


# ---------------------------------------------------------------------------
# Interview
# ---------------------------------------------------------------------------


class InterviewStartRequest(BaseModel):
    company: str = Field(default="", max_length=160)
    role: str = Field(default="", max_length=160)
    experience_level: str = Field(default="", max_length=40)


class InterviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    company: str
    role: str
    experience_level: str
    status: str
    question_index: int
    questions: list[str]
    topic_plan: dict
    created_at: datetime


class InterviewAnswerRequest(BaseModel):
    session_id: int
    answer: str = Field(min_length=1, max_length=4000)


class InterviewAnswerOut(BaseModel):
    question: str
    answer: str
    score: int
    feedback: str
    improvement: str
    next_question: str | None
    session_status: str
    question_index: int


# ---------------------------------------------------------------------------
# Analytics
# ---------------------------------------------------------------------------


class AnalyticsOut(BaseModel):
    total_conversations: int
    total_messages: int
    active_students: int
    tasks_created: int
    tasks_completed: int
    reminders_created: int
    reminders_sent: int
    study_plans_created: int
    ai_requests: int
    avg_response_seconds: float | None
    messages_by_channel: dict[str, int]
    tasks_by_status: dict[str, int]
    messages_last_7_days: list[dict]


# ---------------------------------------------------------------------------
# Channels / notifications
# ---------------------------------------------------------------------------


class ChannelStatusOut(BaseModel):
    channel: str
    status: str  # connected | not_configured | error | disabled
    detail: str = ""
    demo_mode: bool = False


class ChannelsResponse(BaseModel):
    demo_mode: bool
    channels: list[ChannelStatusOut]


class SmartReachRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    title: str = Field(default="", max_length=240)
    priority: str = Field(default="medium", pattern="^(low|medium|high)$")


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    message: str
    priority: str
    channels: list[str]
    status: str
    sent_at: datetime | None
    created_at: datetime


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------


class HealthOut(BaseModel):
    status: str = "healthy"
    app: str = "CampusMate AI"
    demo_mode: bool = True
    llm_connected: bool = False
    caspian_connected: bool = False
    database: str = "postgres"
    version: str = "1.0.0"


class SystemStatusOut(BaseModel):
    backend: str = "healthy"
    database: str = "healthy"
    ai: str = "healthy"
    caspian: str = "healthy"
    telegram: str = "connected"
    discord: str = "connected"


class LinkChannelRequest(BaseModel):
    channel: str = Field(pattern="^(telegram|discord|email)$")
    external_id: str = Field(min_length=1, max_length=200)

