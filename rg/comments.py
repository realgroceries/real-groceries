"""Instagram comments: fetch new ones, auto-reply to plain praise, and send
reply drafts John ticks in the "Reply drafts" GitHub issue.

Why this shape:
- Instagram's API lets our own professional account read and reply to
  comments (Instagram API with Instagram Login, instagram_business_manage_comments).
  Secret IG_ACCESS_TOKEN holds the long-lived token.
- TikTok has no API for reading or replying to comments on a personal
  account, so TikTok replies are drafts only (see docs/agents.md).
- The repo is public. data/inbox keeps comment text and ids (already public on
  Instagram) but never usernames: askers are stored as a short hash.
- Drafts are written by a Claude scheduled task (no API bill) into
  data/inbox/drafts.json. Nothing is sent until John ticks a box, except the
  auto-replies below, which never state a fact.

Files:
  data/inbox/comments.json  {comment_id: {media_id, permalink, post_id, text, at, asker, state}}
      state: new | auto_replied | needs_draft | drafted | sent | answered | ignored
  data/inbox/drafts.json    {comment_id: {reply, note, drafted_at, state, sent_at}}
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

from .config import DATA

API = "https://graph.instagram.com/v23.0"
INBOX = DATA / "inbox"
LABEL = "reply-drafts"
ISSUE_TITLE = "Reply drafts: tick a box to send"
LOOKBACK_DAYS = 21
MAX_AUTO_PER_RUN = 8

PRAISE = {"love", "this", "great", "amazing", "awesome", "thanks", "thank", "you", "so", "helpful", "useful",
          "nice", "cool", "wow", "omg", "yes", "facts", "true", "fr", "needed", "good", "info", "tip", "saved",
          "saving", "perfect", "!", "lol", "same", "real", "yesss", "yess", "🔥", "🙌", "❤️", "👏", "💯"}
THANKS = [
    "Thank you! What should we break down next?",
    "Appreciate you! Got a label that confuses you? Drop it here.",
    "Thanks for watching! Which Austin store should we check next?",
    "Glad it helped! Send it to the person who does your grocery runs.",
]
SPAM = re.compile(r"(https?://|www\.|dm (me|us)|promo|collab|crypto|followers|check my|onlyfans)", re.I)


# ---- storage ------------------------------------------------------------------

def _load(name: str) -> dict:
    p = INBOX / name
    return json.loads(p.read_text()) if p.exists() else {}


def _save(name: str, data: dict) -> None:
    INBOX.mkdir(parents=True, exist_ok=True)
    (INBOX / name).write_text(json.dumps(data, indent=1, ensure_ascii=False, sort_keys=True) + "\n")


def asker_hash(username: str) -> str:
    return "u_" + hashlib.sha256(username.lower().encode()).hexdigest()[:10]


# ---- Instagram API -------------------------------------------------------------

class IGError(Exception):
    """Meta's error, kept readable: code 190 = token problem (subcode 463 = expired), 10/200 = permission."""

    def __init__(self, status: int, err: dict):
        self.status, self.code, self.subcode = status, err.get("code"), err.get("error_subcode")
        self.type, self.msg = err.get("type"), err.get("message") or "unknown error"
        super().__init__(f"HTTP {status} {self.type} code {self.code}/{self.subcode}: {self.msg}")

    @property
    def kind(self) -> str:
        if self.code == 190 and self.subcode in (463, 467):
            return "expired"
        if self.code == 190:
            return "bad_token"
        if self.code in (10, 200, 3) or (self.code or 0) // 100 == 2:
            return "permission"
        return "other"


def _cfg_user_id() -> str | None:
    """Instagram account id from config.yaml (comments.ig_user_id); not secret, it is in the public profile."""
    try:
        from .config import load
        return str((load().get("comments") or {}).get("ig_user_id") or "") or None
    except Exception:
        return None


class IG:
    """Works with either token type John can make in a Meta app:
    - Instagram Login token (starts IG...): graph.instagram.com, account = /me
    - Facebook / unified login token (starts EAA...): graph.facebook.com, account = the Instagram
      professional account linked to a Page the token can see, or IG_USER_ID if set."""

    def __init__(self, token: str | None = None):
        self.token = (token or os.environ.get("IG_ACCESS_TOKEN") or "").strip()
        if not self.token:
            raise RuntimeError("IG_ACCESS_TOKEN is not set")
        if len(self.token) < 60 or self.token.isdigit():
            raise IGError(400, {"code": 190, "type": "Setup", "message":
                                f"IG_ACCESS_TOKEN holds a {len(self.token)}-character value, which looks like an app "
                                "or account ID, not an access token (tokens are 150+ characters starting IG or EAA)"})
        self.facebook = not self.token.startswith("IG")
        self.base = "https://graph.facebook.com/v23.0" if self.facebook else API
        self.user_id = os.environ.get("IG_USER_ID") or _cfg_user_id()
        self._me = None

    def _req(self, method: str, path: str, params: dict | None = None) -> dict:
        params = dict(params or {}, access_token=self.token)
        url = path if path.startswith("http") else f"{self.base}/{path}"
        data = None
        if method == "GET":
            url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
        else:
            data = urllib.parse.urlencode(params).encode()
        req = urllib.request.Request(url, data=data, method=method)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            try:
                err = json.loads(e.read()).get("error") or {}
            except ValueError:
                err = {}
            raise IGError(e.code, err) from None

    def me(self) -> dict:
        if self._me:
            return self._me
        if not self.facebook:
            self._me = self._req("GET", "me", {"fields": "user_id,username"})
            self.user_id = self.user_id or self._me.get("user_id") or self._me.get("id")
            return self._me
        if not self.user_id:
            pages = self._req("GET", "me/accounts", {"fields": "name,instagram_business_account{id,username}"})
            for pg in pages.get("data", []):
                if pg.get("instagram_business_account"):
                    self.user_id = pg["instagram_business_account"]["id"]
                    break
            if not self.user_id:
                raise IGError(400, {"code": 200, "type": "Setup", "message":
                                    "this token can't see an Instagram professional account linked to a Facebook "
                                    "Page; set repo variable IG_USER_ID or use an Instagram Login token"})
        self._me = self._req("GET", self.user_id, {"fields": "id,username"})
        return self._me

    def media(self, since: dt.datetime) -> list[dict]:
        self.me()
        path = "me/media" if not self.facebook else f"{self.user_id}/media"
        out, res = [], self._req("GET", path, {"fields": "id,caption,permalink,timestamp,comments_count", "limit": 50})
        while True:
            for m in res.get("data", []):
                if dt.datetime.fromisoformat(m["timestamp"].replace("+0000", "+00:00")) < since:
                    return out
                out.append(m)
            nxt = res.get("paging", {}).get("next")
            if not nxt:
                return out
            res = self._req("GET", nxt)

    def comments(self, media_id: str) -> list[dict]:
        res = self._req("GET", f"{media_id}/comments",
                        {"fields": "id,text,timestamp,username,replies{id,username}", "limit": 50})
        return res.get("data", [])

    def reply(self, comment_id: str, message: str) -> dict:
        return self._req("POST", f"{comment_id}/replies", {"message": message})

    def private_reply(self, comment_id: str, text: str) -> dict:
        """Instagram private reply: one DM to the commenter, within 7 days of the comment. Needs only
        the comment permissions (instagram_business_manage_comments / instagram_manage_comments)."""
        self.me()
        return self._req("POST", f"{self.user_id}/messages",
                         {"recipient": json.dumps({"comment_id": comment_id}),
                          "message": json.dumps({"text": text})})

    def comment(self, media_id: str, message: str) -> dict:
        return self._req("POST", f"{media_id}/comments", {"message": message})

    def refresh(self) -> dict:
        return self._req("GET", "https://graph.instagram.com/refresh_access_token", {"grant_type": "ig_refresh_token"})


# ---- rules ---------------------------------------------------------------------

GUIDE_REPLY = ("Here you go: our free Austin grocery guide, no signup. It's the link in our bio: "
               "realgroceries.github.io/real-groceries")
SITE = "https://realgroceries.github.io/real-groceries/"
DEFAULT_KEYWORDS = {
    "MAP": {"dm": f"Here's the free Austin market-day map: {SITE}map/  Our free grocery guide: {SITE}",
            "public": "Sent you a DM with the map! It's also the link in our bio.",
            "fallback": "Here's the map: realgroceries.github.io/real-groceries/map (also the link in our bio)."},
    "GUIDE": {"dm": f"Here's our free Austin grocery guide, no signup: {SITE}  Market-day map: {SITE}map/",
              "public": "Sent you a DM with the guide! It's also the link in our bio.", "fallback": GUIDE_REPLY},
}
MAX_KEYWORD_WORDS = 6
LINK_CTA_RE = re.compile(r"link in (?:our )?bio|comment (?:GUIDE|MAP|LINK|EGGS|MEAT|BASKET)\b", re.I)


def _cfg_comments() -> dict:
    try:
        from .config import load
        return load().get("comments") or {}
    except Exception:
        return {}


def keywords(cfg: dict | None = None) -> dict:
    """{KEYWORD: {dm, public, fallback}} from config comments.keywords (same_as aliases resolved)."""
    raw = (cfg if cfg is not None else _cfg_comments()).get("keywords") or DEFAULT_KEYWORDS
    out = {}
    for k, v in raw.items():
        v = raw.get(v["same_as"], {}) if isinstance(v, dict) and v.get("same_as") else v
        if isinstance(v, dict) and v.get("fallback"):
            out[k.upper()] = v
    return out or DEFAULT_KEYWORDS


def keyword_of(text: str, kws: dict | None = None) -> str | None:
    """The keyword a short comment asks for ("MAP", "map please!", "Map 🙏"), or None."""
    kws = kws if kws is not None else keywords()
    words = re.findall(r"[\w']+", text.upper())
    if not words or len(words) > MAX_KEYWORD_WORDS:
        return None
    return next((w for w in words if w in kws), None)


def classify(text: str, kws: dict | None = None) -> str:
    """keyword (MAP/GUIDE: DM the link) | praise (safe to auto-thank) | spam (ignore) |
    needs_draft (Claude drafts, John sends)."""
    t = text.strip()
    if keyword_of(t, kws):
        return "keyword"
    if SPAM.search(t):
        return "spam"
    if "?" in t:
        return "needs_draft"
    words = re.findall(r"[\w']+|[^\w\s]", t.lower())
    if words and len(words) <= 6 and all(w in PRAISE or not w.isalnum() for w in words):
        return "praise"
    return "needs_draft"


def _shortcode(link: str | None) -> str | None:
    m = re.search(r"/(?:p|reel|reels)/([^/?]+)", link or "")
    return m.group(1) if m else None


def _post_ids_by_shortcode() -> dict:
    ledger = json.loads((DATA / "ledger.json").read_text()) if (DATA / "ledger.json").exists() else {}
    return {_shortcode(e.get("permalink")): e.get("post_id") for e in ledger.values() if _shortcode(e.get("permalink"))}


# ---- commands ------------------------------------------------------------------

def send_keyword(ig, comment_id: str, kw: dict, live: bool) -> dict:
    """DM the link (private reply), then a short public reply. If the DM is refused, the public
    reply carries the link. Returns what was sent, for the inbox record."""
    if not live:
        return {"dm": "dry_run", "reply": kw["public"]}
    try:
        ig.private_reply(comment_id, kw["dm"])
    except IGError as err:
        ig.reply(comment_id, kw["fallback"])
        return {"dm": f"failed: {err.kind}: {err.msg}"[:300], "reply": kw["fallback"]}
    ig.reply(comment_id, kw["public"])
    return {"dm": "sent", "reply": kw["public"]}


def fetch(live: bool, ig: IG | None = None, now: dt.datetime | None = None, auto_reply: bool = True,
          kws: dict | None = None) -> dict:
    """Pull new comments on our recent posts; DM links for keywords; auto-thank plain praise;
    queue the rest for drafts."""
    now = now or dt.datetime.now(dt.timezone.utc)
    ig = ig or IG()
    kws = kws if kws is not None else keywords()
    me = ig.me().get("username", "")
    inbox = _load("comments.json")
    posts = _post_ids_by_shortcode()
    stats = {"new": 0, "auto_replied": 0, "needs_draft": 0, "ignored": 0, "dm_sent": 0, "dm_failed": 0}
    auto_sent = 0
    for m in ig.media(now - dt.timedelta(days=LOOKBACK_DAYS)):
        if not m.get("comments_count"):
            continue
        for c in ig.comments(m["id"]):
            if c.get("username", "").lower() == me.lower() or c["id"] in inbox:
                continue
            ours = any(r.get("username", "").lower() == me.lower() for r in (c.get("replies") or {}).get("data", []))
            kind = classify(c.get("text", ""), kws)
            rec = {"media_id": m["id"], "permalink": m.get("permalink"),
                   "post_id": posts.get(_shortcode(m.get("permalink"))), "text": c.get("text", ""),
                   "at": c.get("timestamp"), "asker": asker_hash(c.get("username", "?")), "state": "new"}
            stats["new"] += 1
            if ours:
                rec["state"] = "answered"
            elif kind == "spam":
                rec["state"] = "ignored"
                stats["ignored"] += 1
            elif kind == "keyword":
                # Keyword asks are the point of every caption's CTA, so they skip the per-run cap
                # (the cap guards the generic thank-yous) and send even when auto_thank is off.
                word = keyword_of(c.get("text", ""), kws)
                sent = send_keyword(ig, c["id"], kws[word], live)
                rec.update(state="auto_replied", keyword=word, dm=sent["dm"], reply=sent["reply"],
                           replied_at=now.isoformat(timespec="seconds"))
                stats["auto_replied"] += 1
                stats["dm_sent" if sent["dm"] in ("sent", "dry_run") else "dm_failed"] += 1
            elif kind == "praise" and auto_reply and auto_sent < MAX_AUTO_PER_RUN:
                msg = THANKS[int(hashlib.sha256(c["id"].encode()).hexdigest(), 16) % len(THANKS)]
                if live:
                    ig.reply(c["id"], msg)
                rec.update(state="auto_replied", reply=msg, replied_at=now.isoformat(timespec="seconds"))
                auto_sent += 1
                stats["auto_replied"] += 1
            else:
                rec["state"] = "needs_draft"
                stats["needs_draft"] += 1
            inbox[c["id"]] = rec
    _save("comments.json", inbox)
    return stats


def cta_old_posts(live: bool, ig: IG | None = None, text: str | None = None,
                  now: dt.datetime | None = None, days: int = 60) -> list[str]:
    """Leave one comment with the link CTA on each published post whose caption has none.

    Instagram's API can't edit a published caption (IG Media updates only comment_enabled), so
    posts from before Dec 8, 2026 get the CTA as our own comment. Recorded in
    data/inbox/cta_comments.json so a post never gets two."""
    if not text:
        try:
            from .config import load
            from .pipeline import keyword_line
            text = keyword_line(load(), {"link_cta": None, "cta_keyword": "MAP"}, "instagram")
        except Exception:
            text = ""
    if not text:
        return []
    now = now or dt.datetime.now(dt.timezone.utc)
    ig = ig or IG()
    done = _load("cta_comments.json")
    posted = []
    for m in ig.media(now - dt.timedelta(days=days)):
        if m["id"] in done or LINK_CTA_RE.search(m.get("caption") or ""):
            continue
        cid = ig.comment(m["id"], text).get("id") if live else "dry_run"
        done[m["id"]] = {"permalink": m.get("permalink"), "comment_id": cid,
                         "at": now.isoformat(timespec="seconds")}
        posted.append(m["id"])
    if posted and live:
        _save("cta_comments.json", done)
    return posted


def first_comments_for_recovered(live: bool, ig: IG | None = None, now: dt.datetime | None = None) -> list[str]:
    """Post the sources first comment on posts that went live although Buffer showed an error.

    Buffer only adds the first comment to posts it knows it published, so when Instagram flags a
    post as "potential spam" but publishes it anyway (pipeline.confirm marks it first_comment_pending),
    the sources comment never appears. Recorded in data/inbox/first_comments.json."""
    from .ledger import Ledger
    from .config import ROOT
    pending = {k: e for k, e in Ledger(live).entries.items()
               if e.get("first_comment_pending") and e.get("permalink") and e.get("manifest")}
    done = _load("first_comments.json")
    todo = {k: e for k, e in pending.items() if k not in done}
    if not todo:
        return []
    now = now or dt.datetime.now(dt.timezone.utc)
    ig = ig or IG()
    by_link = {(m.get("permalink") or "").rstrip("/"): m for m in ig.media(now - dt.timedelta(days=7))}
    posted = []
    for key, e in todo.items():
        m = by_link.get(e["permalink"].rstrip("/"))
        text = (json.loads((ROOT / e["manifest"]).read_text()).get("first_comment") or "").strip()
        if not m or not text:
            continue
        cid = ig.comment(m["id"], text).get("id") if live else "dry_run"
        done[key] = {"media_id": m["id"], "comment_id": cid, "at": now.isoformat(timespec="seconds")}
        posted.append(key)
    if posted and live:
        _save("first_comments.json", done)
    return posted


ITEM = re.compile(r"^- \[(?P<x>[ xX])\] \*\*#(?P<n>\d+)\*\*.*?<!-- cid:(?P<cid>[\w-]+) -->\s*$", re.M)
REPLY = re.compile(r"reply:\s*“(?P<reply>.*?)”", re.S)


def issue_body(inbox: dict, drafts: dict) -> str:
    lines = ["Tick a box to post that reply on Instagram. To change a reply, edit the text inside the quotes "
             "first, save, then tick. Sent replies move to the bottom.", "",
             "TikTok comments can't be read automatically. Paste them in a comment below and the next drafting run "
             "replies with drafts you can copy into TikTok.", "", "## Waiting"]
    pending, sent = [], []
    for n, (cid, d) in enumerate(sorted(drafts.items(), key=lambda kv: kv[1].get("drafted_at", "")), start=1):
        c = inbox.get(cid, {})
        text = (c.get("text") or "").replace("\n", " ")[:200]
        where = c.get("permalink") or "post"
        if d.get("state") == "sent":
            sent.append(f"- ✅ **#{n}** “{text}” → “{d['reply']}”")
        elif d.get("state") == "skip":
            continue
        else:
            note = f" _({d['note']})_" if d.get("note") else ""
            pending.append(f"- [ ] **#{n}** on [{c.get('post_id') or 'post'}]({where}): “{text}”{note}\n"
                           f"  reply: “{d['reply']}” <!-- cid:{cid} -->")
    lines += pending or ["Nothing waiting."]
    lines += ["", "## Sent", *(sent[-30:] or ["None yet."])]
    return "\n".join(lines) + "\n"


def parse_ticked(body: str) -> list[tuple[str, str]]:
    """[(comment_id, reply_text)] for ticked items, using the text as John left it."""
    out = []
    blocks = re.split(r"\n(?=- \[)", body)
    for b in blocks:
        m = re.match(r"- \[(?P<x>[ xX])\].*?<!-- cid:(?P<cid>[\w-]+) -->", b, re.S)
        if not m or m.group("x") == " ":
            continue
        r = REPLY.search(b)
        if r:
            out.append((m.group("cid"), r.group("reply").strip()))
    return out


# ---- GitHub issue + push ------------------------------------------------------

def _gh(method: str, path: str, payload: dict | None = None) -> dict | list:
    token, repo = os.environ["GITHUB_TOKEN"], os.environ["GITHUB_REPOSITORY"]
    url = f"https://api.github.com/repos/{repo}/{path}" if not path.startswith("http") else path
    req = urllib.request.Request(url, method=method, data=json.dumps(payload).encode() if payload else None,
                                 headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
        return json.loads(raw) if raw else {}


def _issue() -> dict | None:
    found = _gh("GET", f"issues?labels={LABEL}&state=open&per_page=5")
    return found[0] if found else None


def _push(title: str, body: str, click: str | None = None) -> None:
    topic = os.environ.get("RG_NTFY_TOPIC")
    if not topic:
        return
    headers = {"Title": title[:200]}
    if click:
        headers["Click"] = click
    req = urllib.request.Request(f"https://ntfy.sh/{topic}", data=body.encode()[:3500], method="POST", headers=headers)
    urllib.request.urlopen(req, timeout=30).read()


def sync(live: bool) -> str:
    """Write the drafts issue; push a phone notice when new drafts arrived since the last sync."""
    inbox, drafts = _load("comments.json"), _load("drafts.json")
    fresh = [cid for cid, d in drafts.items() if d.get("state", "draft") == "draft" and not d.get("announced")]
    body = issue_body(inbox, drafts)
    if not live:
        print(body)
        return "dry run"
    issue = _issue()
    if issue is None:
        if not fresh:
            return "no drafts"
        issue = _gh("POST", "issues", {"title": ISSUE_TITLE, "body": body, "labels": [LABEL]})
    elif issue.get("body") != body:
        _gh("PATCH", f"issues/{issue['number']}", {"body": body})
    if fresh:
        _push(f"Real Groceries: {len(fresh)} reply drafts", "Open the issue and tick the ones to send.",
              issue.get("html_url"))
        for cid in fresh:
            drafts[cid]["announced"] = True
        _save("drafts.json", drafts)
    return f"issue #{issue['number']}, {len(fresh)} new"


def send_ticked(live: bool, body: str, sender: str, ig: IG | None = None) -> list[str]:
    """Post replies John ticked. Only people with write access to the repo count."""
    if live:
        perm = _gh("GET", f"collaborators/{sender}/permission").get("permission")
        if perm not in ("admin", "write", "maintain"):
            raise PermissionError(f"{sender} can't send replies (permission {perm})")
    ig = ig or (IG() if live else None)
    inbox, drafts = _load("comments.json"), _load("drafts.json")
    sent = []
    for cid, text in parse_ticked(body):
        d = drafts.get(cid)
        if not d or d.get("state") == "sent" or not text:
            continue
        if live:
            ig.reply(cid, text)
        d.update(state="sent", reply=text, sent_at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
        if cid in inbox:
            inbox[cid]["state"] = "sent"
        sent.append(cid)
    _save("drafts.json", drafts)
    _save("comments.json", inbox)
    return sent
