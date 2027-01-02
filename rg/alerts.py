"""Alerts to John: GitHub issue (GitHub emails the repo owner), phone push via
ntfy (free app), optional direct email over SMTP. Dry runs only record alerts
in data/dryrun/alerts.log."""
from __future__ import annotations

import datetime as dt
import json
import os
import smtplib
import urllib.request
from email.message import EmailMessage
from urllib.parse import urlparse

from .config import DATA


def send(title: str, body: str, live: bool, level: str = "warning", label: str = "alert") -> None:
    stamp = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    log = (DATA if live else DATA / "dryrun") / "alerts.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a") as f:
        f.write(json.dumps({"at": stamp, "level": level, "title": title, "body": body}) + "\n")
    if not live:
        print(f"[dry-run alert] {title}: {body}")
        return
    errors = []
    try:
        _github_issue(title, body, label)
    except Exception as e:  # keep going; another channel may work
        errors.append(f"github: {e}")
    try:
        _ntfy(title, body, level)
    except Exception as e:
        errors.append(f"ntfy: {e}")
    try:
        _email(title, body)
    except Exception as e:
        errors.append(f"email: {e}")
    if errors:
        print("alert channel errors:", errors)


def sent_within(title: str, live: bool, hours: float) -> bool:
    """Was an alert with this title already sent in the last `hours`? (alerts.log is committed after each run.)"""
    log = (DATA if live else DATA / "dryrun") / "alerts.log"
    if not log.exists():
        return False
    since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=hours)
    return any(a.get("title") == title and dt.datetime.fromisoformat(a["at"]) >= since
               for a in map(json.loads, filter(str.strip, log.read_text().splitlines())))


def push(title: str, body: str, live: bool, click: str | None = None) -> None:
    """Phone push only (ntfy), for to-dos like adding a poll sticker. No GitHub issue, no email."""
    stamp = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    log = (DATA if live else DATA / "dryrun") / "alerts.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a") as f:
        f.write(json.dumps({"at": stamp, "level": "push", "title": title, "body": body}) + "\n")
    if not live:
        print(f"[dry-run push] {title}: {body}")
        return
    try:
        _ntfy(title, body, "info", click)
    except Exception as e:
        print("ntfy push error:", e)


def _github_issue(title, body, label="alert"):
    token, repo = os.environ.get("GITHUB_TOKEN"), os.environ.get("GITHUB_REPOSITORY")
    if not (token and repo):
        return
    req = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/issues", method="POST",
        data=json.dumps({"title": f"[Real Groceries] {title}", "body": body, "labels": [label]}).encode(),
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"})
    urllib.request.urlopen(req, timeout=30).read()


def _ntfy(title, body, level, click=None):
    topic = os.environ.get("RG_NTFY_TOPIC")
    if not topic:
        return
    req = urllib.request.Request(f"https://ntfy.sh/{topic}", data=body.encode()[:3500], method="POST",
                                 headers={"Title": f"Real Groceries: {title}"[:200],
                                          "Priority": "high" if level == "error" else "default",
                                          **({"Click": click} if click else {})})
    urllib.request.urlopen(req, timeout=30).read()


def _email(title, body):
    url = os.environ.get("RG_ALERT_SMTP")  # smtps://user:app-password@smtp.gmail.com:465
    to = os.environ.get("RG_ALERT_EMAIL_TO")
    if not (url and to):
        return
    u = urlparse(url)
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = f"Real Groceries: {title}", u.username, to
    msg.set_content(body)
    with smtplib.SMTP_SSL(u.hostname, u.port or 465, timeout=30) as s:
        s.login(u.username, u.password)
        s.send_message(msg)
