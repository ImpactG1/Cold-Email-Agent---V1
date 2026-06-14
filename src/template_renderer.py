"""Template-based email renderer with optional Groq personalization."""

from __future__ import annotations

import re
from pathlib import Path

from groq import Groq

from src.config import AgentConfig
from src.excel_handler import Prospect

GROQ_PERSONALIZATION_PROMPT = """Write exactly ONE short, natural sentence (max 25 words) to open a cold email
to a job recruiter. Reference their company subtly. Be professional, not salesy.

Recruiter: {prospect_full_name}
Company: {prospect_company_name}

Return only the sentence, no quotes or labels."""


class TemplateRenderer:
    def __init__(self, config: AgentConfig):
        self.config = config
        self.template_path = config.template_path
        self._groq_client: Groq | None = None

    @property
    def groq_client(self) -> Groq:
        if not self.config.groq_api_key:
            raise ValueError(
                "GROQ_API_KEY is required because your template uses {{personalized_line}}. "
                "Add it to .env or remove {{personalized_line}} from your template."
            )
        if self._groq_client is None:
            self._groq_client = Groq(api_key=self.config.groq_api_key)
        return self._groq_client

    def _load_template(self) -> tuple[str, str]:
        if not self.template_path.exists():
            raise FileNotFoundError(
                f"Email template not found at {self.template_path}. "
                "Edit config/email_template.txt with your cold email."
            )

        content = self.template_path.read_text(encoding="utf-8")
        if not content.strip():
            raise ValueError("Email template is empty. Add your cold email to config/email_template.txt.")

        subject = ""
        body = content

        if content.startswith("Subject:"):
            parts = re.split(r"\n---\n", content, maxsplit=1)
            subject_line = parts[0].strip()
            subject = subject_line.removeprefix("Subject:").strip()
            body = parts[1].strip() if len(parts) > 1 else ""

        if not subject or not body:
            raise ValueError(
                "Template must have 'Subject: ...' on the first line and body after a '---' separator."
            )

        return subject, body

    def _format_list(self, items: list | None) -> str:
        if not items:
            return ""
        return ", ".join(str(i) for i in items)

    def _build_variables(self, prospect: Prospect) -> dict[str, str]:
        profile = self.config.user_profile
        return {
            "prospect_first_name": prospect.first_name,
            "prospect_full_name": prospect.prospect_full_name,
            "prospect_company_name": prospect.prospect_company_name,
            "contact_email": prospect.contact_professions_email,
            "sender_name": profile.get("name", self.config.smtp.sender_name),
            "sender_email": self.config.smtp.sender_email,
            "current_role": str(profile.get("current_role", "")),
            "target_role": str(profile.get("target_role", "")),
            "years_experience": str(profile.get("years_experience", "")),
            "skills": self._format_list(profile.get("skills")),
            "highlights": self._format_list(profile.get("highlights")),
            "portfolio_url": str(profile.get("portfolio_url", "")),
            "linkedin_url": str(profile.get("linkedin_url", "")),
            "resume_filename": self.config.resume_path.name if self.config.resume_path else "",
        }

    def _substitute(self, text: str, variables: dict[str, str]) -> str:
        def replace(match: re.Match) -> str:
            key = match.group(1).strip()
            return variables.get(key, match.group(0))

        return re.sub(r"\{\{(\w+)\}\}", replace, text)

    def _generate_personalized_line(self, prospect: Prospect) -> str:
        prompt = GROQ_PERSONALIZATION_PROMPT.format(
            prospect_full_name=prospect.prospect_full_name,
            prospect_company_name=prospect.prospect_company_name,
        )
        response = self.groq_client.chat.completions.create(
            model=self.config.groq_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=60,
        )
        return (response.choices[0].message.content or "").strip()

    def generate(self, prospect: Prospect) -> dict[str, str]:
        subject_template, body_template = self._load_template()
        variables = self._build_variables(prospect)

        if "{{personalized_line}}" in subject_template + body_template:
            variables["personalized_line"] = self._generate_personalized_line(prospect)

        subject = self._substitute(subject_template, variables).strip()
        body = self._substitute(body_template, variables).strip()

        unresolved = re.findall(r"\{\{(\w+)\}\}", subject + body)
        if unresolved:
            raise ValueError(
                f"Unresolved template placeholders: {', '.join(set(unresolved))}. "
                "Check config/email_template.txt."
            )

        return {"subject": subject, "body": body}
