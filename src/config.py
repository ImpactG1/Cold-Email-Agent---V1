"""Configuration loader for the Cold Email Agent."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent

REQUIRED_COLUMNS = [
    "row_num",
    "prospect_full_name",
    "prospect_company_name",
    "contact_professions_email",
]

STATUS_COLUMNS = [
    "email_status",
    "sent_at",
    "email_subject",
    "error_message",
]


@dataclass
class SMTPConfig:
    host: str
    port: int
    user: str
    password: str
    sender_name: str
    sender_email: str


@dataclass
class AgentConfig:
    groq_api_key: str | None
    groq_model: str
    smtp: SMTPConfig
    dry_run: bool
    email_delay_seconds: int
    template_path: Path
    resume_path: Path | None
    user_profile: dict = field(default_factory=dict)
    project_root: Path = PROJECT_ROOT


def load_user_profile(path: Path | None = None) -> dict:
    profile_path = path or PROJECT_ROOT / "config" / "user_profile.yaml"
    if not profile_path.exists():
        raise FileNotFoundError(
            f"User profile not found at {profile_path}. "
            "Copy config/user_profile.yaml and fill in your details."
        )
    with open(profile_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _resolve_path(raw: str, base: Path = PROJECT_ROOT) -> Path:
    path = Path(raw)
    return path if path.is_absolute() else base / path


def load_config(env_path: Path | None = None) -> AgentConfig:
    env_file = env_path or PROJECT_ROOT / ".env"
    load_dotenv(env_file)

    profile = load_user_profile()

    groq_key = os.getenv("GROQ_API_KEY", "")
    if groq_key.startswith("gsk_your"):
        groq_key = ""

    smtp_user = os.getenv("SMTP_USER", "")
    smtp_password = os.getenv("SMTP_PASSWORD", "")
    sender_email = os.getenv("SENDER_EMAIL", smtp_user)

    if not smtp_user or smtp_password == "your-app-password":
        raise ValueError(
            "SMTP credentials missing. Copy .env.example to .env and configure SMTP."
        )

    template_raw = os.getenv("EMAIL_TEMPLATE_PATH", "config/email_template.txt")
    template_path = _resolve_path(template_raw)

    resume_raw = os.getenv("RESUME_PATH") or profile.get("resume_path", "")
    resume_path = _resolve_path(resume_raw) if resume_raw else None

    return AgentConfig(
        groq_api_key=groq_key,
        groq_model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        smtp=SMTPConfig(
            host=os.getenv("SMTP_HOST", "smtp.gmail.com"),
            port=int(os.getenv("SMTP_PORT", "587")),
            user=smtp_user,
            password=smtp_password,
            sender_name=os.getenv("SENDER_NAME", "Job Seeker"),
            sender_email=sender_email,
        ),
        dry_run=os.getenv("DRY_RUN", "true").lower() in ("true", "1", "yes"),
        email_delay_seconds=int(os.getenv("EMAIL_DELAY_SECONDS", "30")),
        template_path=template_path,
        resume_path=resume_path,
        user_profile=profile,
    )
