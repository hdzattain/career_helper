"""Headhunter channel — email-first (low risk → can be auto).
Sends via SMTP if SMTP_* env is set; otherwise returns a ready-to-send draft.
This is where '和猎头交互、留微信' happens through email."""
import os, smtplib
from email.mime.text import MIMEText
from .base import BaseAdapter

class HeadhunterAdapter(BaseAdapter):
    name = "headhunter"
    def __init__(self):
        self.host = os.getenv("SMTP_HOST", ""); self.port = int(os.getenv("SMTP_PORT", "465"))
        self.user = os.getenv("SMTP_USER", ""); self.pwd = os.getenv("SMTP_PASS", "")
        self.to_default = os.getenv("HEADHUNTER_TO", "")
    def search(self, query="", location="", limit=20):
        return []  # headhunters reach out; discovery handled via email ingestion elsewhere
    def send(self, payload):
        to = payload.get("to") or self.to_default
        subject = f"[求职] {payload.get('company','')} {payload.get('job_title','')} - 黄德臻/Johnson"
        body = payload.get("message", "")
        if not (self.host and self.user and self.pwd and to):
            return {"draft": {"to": to or "<headhunter-email>", "subject": subject, "body": body},
                    "note": "set SMTP_HOST/USER/PASS + HEADHUNTER_TO to actually send"}
        msg = MIMEText(body, "plain", "utf-8")
        msg["Subject"] = subject; msg["From"] = self.user; msg["To"] = to
        with smtplib.SMTP_SSL(self.host, self.port) as s:
            s.login(self.user, self.pwd); s.sendmail(self.user, [to], msg.as_string())
        return {"sent": True, "to": to, "subject": subject}
