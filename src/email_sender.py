"""SMTP email sender with resume attachment support."""

from __future__ import annotations

import mimetypes
import smtplib
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from src.config import AgentConfig
from src.excel_handler import Prospect


class EmailSender:
    def __init__(self, config: AgentConfig):
        self.config = config

    def _attach_resume(self, msg: MIMEMultipart) -> None:
        resume_path = self.config.resume_path
        if not resume_path or not resume_path.exists():
            return

        mime_type, _ = mimetypes.guess_type(resume_path)
        maintype, subtype = (mime_type or "application/octet-stream").split("/", 1)

        with open(resume_path, "rb") as f:
            attachment = MIMEApplication(f.read(), _subtype=subtype)
            attachment.add_header(
                "Content-Disposition",
                "attachment",
                filename=resume_path.name,
            )
            msg.attach(attachment)

    def send(self, prospect: Prospect, subject: str, body: str) -> None:
        if self.config.dry_run:
            return

        msg = MIMEMultipart("mixed")
        msg["Subject"] = subject
        msg["From"] = f"{self.config.smtp.sender_name} <{self.config.smtp.sender_email}>"
        msg["To"] = prospect.contact_professions_email

        plain_body = body.strip()
        html_body = plain_body.replace("\n", "<br>\n")

        alt_part = MIMEMultipart("alternative")
        alt_part.attach(MIMEText(plain_body, "plain", "utf-8"))
        alt_part.attach(MIMEText(f"<html><body>{html_body}</body></html>", "html", "utf-8"))
        msg.attach(alt_part)

        self._attach_resume(msg)

        with smtplib.SMTP(self.config.smtp.host, self.config.smtp.port) as server:
            server.starttls()
            server.login(self.config.smtp.user, self.config.smtp.password)
            server.sendmail(
                self.config.smtp.sender_email,
                prospect.contact_professions_email,
                msg.as_string(),
            )

    def resume_attachment_note(self) -> str:
        resume_path = self.config.resume_path
        if resume_path and resume_path.exists():
            return f"Resume attached: {resume_path.name}"
        if resume_path:
            return f"Resume not found: {resume_path}"
        return "No resume configured"
