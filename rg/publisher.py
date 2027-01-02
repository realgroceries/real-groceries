"""Publishing clients.

BufferClient talks to Buffer's GraphQL API (https://api.buffer.com) with a
personal API key from the BUFFER_API_KEY secret. FakeBuffer is used for every
dry run: it keeps its own queue in memory, never touches the network, and can
be told to fail on purpose so the failure paths get exercised.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import os
import urllib.error
import urllib.request
import uuid

API = "https://api.buffer.com"


class BufferAuthError(Exception):
    """Buffer refuses the API key (expired, revoked or mistyped). Deliberately not a PublishError: code that
    treats a PublishError as "this one post failed" or "already gone from Buffer" must not guess from it,
    because the queued posts are still there and would go out twice. The command line stops and alerts once."""


class PublishError(Exception):
    pass


def ig_metadata(post: dict, ai_disclosure: bool) -> dict:
    is_reel = post["format"] == "reel"
    return {"instagram": {
        "type": "reel" if is_reel else "post",
        "shouldShareToFeed": True,
        "isAiGenerated": bool(ai_disclosure and is_reel and post.get("ai_voice", True)),
        **({"firstComment": post["first_comment"]} if post.get("first_comment") else {}),
    }}


def tiktok_caption(caption: str, ai_voice: bool, max_tags: int = 5) -> str:
    """TikTok via Buffer allows 5 hashtags. Buffer's API has no TikTok AI label, so say it in words."""
    kept, out = 0, []
    for w in caption.split(" "):
        if w.startswith("#") and len(w) > 1:
            kept += 1
            if kept > max_tags:
                continue
        out.append(w)
    # No AI-voice caption line (John, Dec 8 2026). TikTok's AI label follows config tiktok_ai_label (off).
    return re.sub(r"[ \t]+\n", "\n", " ".join(out)).strip()[:2200]


def assets_for(post: dict, media_urls: list[str], thumb_ms: int = 500, alts: list[str] | None = None) -> list[dict]:
    if post["format"] == "reel":
        return [{"video": {"url": media_urls[0], "metadata": {"thumbnailOffset": thumb_ms}}}]
    out = []
    for i, u in enumerate(media_urls):
        alt = (alts or [])[i] if alts and i < len(alts) else ""
        out.append({"image": {"url": u, **({"metadata": {"altText": alt}} if alt else {})}})
    return out


def slide_alts(manifest: dict) -> list[str]:
    """Alt text per carousel slide (screen readers, and Instagram uses it to understand the image)."""
    alts = []
    for i, s in enumerate(manifest.get("slides") or []):
        title = manifest["hook"]["screen"] if i == 0 else s.get("title") or s.get("myth") or ""
        bits = [title]
        if s.get("type") == "myth_fact":
            bits = [f"Myth: {s['myth']}", f"Fact: {s['fact']}"]
        for p in s.get("products") or []:
            bits.append(f"{p['name']}, {p.get('size', '')}, {p['price']} ({p.get('unit', '')}). Ingredients: "
                        + ", ".join(x.strip() for x in p.get("ingredients", [])))
        for t in s.get("tiles") or []:
            bits.append(t["label"])
        for c in s.get("cards") or []:
            bits.append(f"{c['label']}: {c['price']} {c.get('unit', '')}")
        if s.get("type") == "swap":
            for k, lab in (("buy", "If you buy"), ("try", "Try")):
                x = s.get(k) or {}
                bits.append(f"{lab}: {x.get('name', '')}, {x.get('size', '')}, {x.get('price', '')} ({x.get('unit', '')})")
        if s.get("type") == "store":
            bits += [f"Fridge: {s.get('fridge', '')}", f"Freezer: {s.get('freezer', '')}", s.get("tip", "")]
        if s.get("note"):
            bits.append(s["note"])
        if s.get("type") == "inside":
            pr = s.get("product") or {}
            bits = [f"Drawn illustration: {pr.get('name', '')} {pr.get('size', '')} next to a clear bottle with one "
                    "layer per ingredient, in label order", "Ingredients: " + ", ".join(s.get("items") or [])]
        for it in s.get("items") or []:
            if isinstance(it, dict):
                txt = it.get("text") or ", ".join(str(it[k]) for k in ("name", "short", "cost", "price", "unit")
                                                  if it.get(k) and not (k == "short" and it.get("name")))
                if txt:
                    bits.append(txt)
        if s.get("sub"):
            bits.append(s["sub"])
        if s.get("body"):
            bits.append(s["body"])
        alts.append(re.sub(r"\s+", " ", " ".join(b if b[-1] in ".?!:" else b + "." for b in bits if b)).strip()[:1000])
    return alts


TT_BASE_TAGS = ["#austin", "#atx", "#groceryshopping"]


def tiktok_text(manifest: dict) -> str:
    """TikTok's own caption: the comment-keyword line first (John, Dec 8 2026), then the hook, a plain
    keyword line for TikTok search, short body, the CTA, sources and up to 5 hashtags. No AI-voice line:
    Buffer sets TikTok's AI label. Not a copy of the Instagram caption."""
    first = (manifest.get("keyword_line_tiktok") or "").strip()
    if manifest.get("tiktok_text"):  # posts that write their own (weekend post: no Instagram @handles)
        own = manifest["tiktok_text"].strip()
        return (f"{first}\n\n{own}" if first and not own.startswith(first) else own)[:2200]
    cap = manifest.get("caption", "")
    ig_first = (manifest.get("keyword_line") or "").strip()
    if ig_first and cap.startswith(ig_first):
        cap = cap[len(ig_first):].lstrip()
    tags = [w for w in re.findall(r"#\w+", cap)]
    body = re.sub(r"#\w+", "", cap.split("\n\n")[0]).strip()
    topic = (manifest.get("topic") or "").strip()
    text_all = f"{topic} {cap}".lower()
    extra = ["#heb"] if "h-e-b" in text_all or "heb" in text_all else []
    seen, final = set(), []
    for t in extra + tags + TT_BASE_TAGS:
        if t.lower() not in seen:
            seen.add(t.lower())
            final.append(t)
    sources = ""
    m = re.search(r"(Sources?:[^\n]+)", cap)
    if m:
        sources = m.group(1)[:300]
    cta = (manifest.get("cta") or "").strip()
    if first:
        cta = "\n".join(l for l in cta.split("\n")
                        if not re.search(r"link in (?:our )?bio|comment (?:GUIDE|MAP|LINK|EGGS|MEAT|BASKET)\b", l, re.I))
    parts = [first, manifest["hook"]["screen"], f"{topic} | Austin grocery prices and labels" if topic else "",
             body if body != manifest["hook"]["screen"] else "", cta, sources, " ".join(final[:5])]
    return "\n\n".join(p for p in parts if p).strip()[:2200]


def _iso(t: dt.datetime) -> str:
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _norm(text: str) -> str:
    return " ".join((text or "").split())


def match_live_copy(nodes: list[dict], text: str, start: dt.datetime, end: dt.datetime,
                    exclude: str | None = None) -> dict | None:
    want = _norm(text)
    for n in nodes:
        when = n.get("sentAt") or n.get("dueAt")
        if not (n.get("externalLink") and when) or n.get("id") == exclude:
            continue
        t = dt.datetime.fromisoformat(when.replace("Z", "+00:00"))
        if start <= t <= end and _norm(n.get("text")) == want:
            return n
    return None


class BufferClient:
    def __init__(self, api_key: str | None = None):
        self.key = api_key or os.environ.get("BUFFER_API_KEY")
        if not self.key:
            raise PublishError("BUFFER_API_KEY secret is not set")

    def _gql(self, query: str, variables: dict | None = None) -> dict:
        body = json.dumps({"query": query, "variables": variables or {}}).encode()
        req = urllib.request.Request(API, data=body, method="POST", headers={
            "Authorization": f"Bearer {self.key}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read())
        except urllib.error.HTTPError as e:
            detail = e.read()[:300]
            if e.code == 401:
                raise BufferAuthError(f"Buffer HTTP 401: {detail!r}") from e
            raise PublishError(f"Buffer HTTP {e.code}: {detail!r}") from e
        if data.get("errors"):
            if any((x.get("extensions") or {}).get("code") == "UNAUTHENTICATED" for x in data["errors"]):
                raise BufferAuthError(f"Buffer error: {data['errors']}")
            raise PublishError(f"Buffer error: {data['errors']}")
        return data["data"]

    def create(self, channel_id: str, text: str, due_at: str, assets: list, metadata: dict,
               scheduling: str = "automatic") -> dict:
        q = """mutation($input: CreatePostInput!) { createPost(input: $input) {
              ... on PostActionSuccess { post { id status dueAt } }
              ... on MutationError { message } } }"""
        inp = {"channelId": channel_id, "text": text, "schedulingType": scheduling,
               "mode": "customScheduled", "dueAt": due_at, "assets": assets,
               "metadata": metadata, "aiAssisted": True}
        res = self._gql(q, {"input": inp})["createPost"]
        if "post" not in res:
            raise PublishError(res.get("message", "createPost failed"))
        return res["post"]

    def get(self, post_id: str) -> dict:
        q = """query($input: PostInput!) { post(input: $input) {
              id status dueAt sentAt externalLink text error { message } } }"""
        return self._gql(q, {"input": {"id": post_id}})["post"]

    def find_existing(self, org_id: str, channel_id: str, due_at: str, text: str) -> dict | None:
        """Look for a post already queued for this slot with the same text."""
        q = """query($input: PostsInput!) { posts(first: 50, input: $input) {
              edges { node { id status dueAt text } } } }"""
        inp = {"organizationId": org_id, "filter": {"channelIds": [channel_id],
               "status": ["scheduled", "sending", "sent", "draft"]}}
        for e in self._gql(q, {"input": inp})["posts"]["edges"]:
            n = e["node"]
            if n["dueAt"] and n["dueAt"][:16] == due_at[:16] and n["text"].strip() == text.strip():
                return n
        return None

    def find_live_copy(self, org_id: str | None, channel_id: str, text: str, after: str,
                       window_min: int = 120, exclude: str | None = None) -> dict | None:
        """A sent post on this channel with the same caption, published within window_min of `after`.

        Instagram sometimes answers Buffer's publish call with "flagged this post as potential spam"
        and publishes the post anyway; Buffer then lists it as a separate post (via "network") with
        the permalink, while the scheduled one stays in "error" (Dec 8-9, 2026)."""
        q = """query($input: PostsInput!) { posts(first: 40, input: $input) {
              edges { node { id status dueAt sentAt text externalLink } } } }"""
        start = dt.datetime.fromisoformat(after.replace("Z", "+00:00")) - dt.timedelta(minutes=10)
        end = start + dt.timedelta(minutes=window_min + 10)
        base = {"organizationId": org_id, "filter": {"channelIds": [channel_id], "status": ["sent"]}}
        tries = [dict(base, filter=dict(base["filter"], dueAt={"start": _iso(start), "end": _iso(end)})),
                 dict(base, sort=[{"field": "dueAt", "direction": "desc"}]), base]
        for inp in tries:
            try:
                edges = self._gql(q, {"input": inp})["posts"]["edges"]
            except PublishError:
                continue
            return match_live_copy([e["node"] for e in edges], text, start, end, exclude)
        return None

    def ids(self) -> list[dict]:
        """Organization and channel ids, for the RG_BUFFER_ORG_ID / RG_BUFFER_CHANNEL_ID variables."""
        orgs = self._gql("query { account { organizations { id name } } }")["account"]["organizations"]
        q = """query($input: ChannelsInput!) { channels(input: $input) { id name service type } }"""
        return [{"org": o, "channels": self._gql(q, {"input": {"organizationId": o["id"]}})["channels"]} for o in orgs]

    def delete(self, post_id: str) -> None:
        q = """mutation($input: DeletePostInput!) { deletePost(input: $input) { __typename } }"""
        self._gql(q, {"input": {"id": post_id}})

    def metrics(self, post_id: str) -> dict:
        q = """query($input: PostInput!) { post(input: $input) {
              id sentAt externalLink metrics { type value unit } metricsUpdatedAt } }"""
        return self._gql(q, {"input": {"id": post_id}})["post"]


class FakeBuffer:
    """In-memory stand-in for dry runs and tests."""

    def __init__(self, fail_next_create: int = 0):
        self.queue: dict[str, dict] = {}
        self.fail_next_create = fail_next_create
        self.create_calls = 0

    def create(self, channel_id, text, due_at, assets, metadata, scheduling="automatic"):
        self.create_calls += 1
        if self.fail_next_create > 0:
            self.fail_next_create -= 1
            raise PublishError("simulated upload failure: media URL returned 502")
        pid = "dry_" + uuid.uuid4().hex[:10]
        self.queue[pid] = {"id": pid, "status": "scheduled", "dueAt": due_at, "text": text,
                           "assets": assets, "metadata": metadata, "externalLink": None,
                           "schedulingType": scheduling}
        return self.queue[pid]

    def get(self, post_id):
        if post_id not in self.queue:
            raise PublishError(f"post {post_id} not found")
        return self.queue[post_id]

    def find_existing(self, org_id, channel_id, due_at, text):
        for p in self.queue.values():
            if p["dueAt"][:16] == due_at[:16] and p["text"].strip() == text.strip():
                return p
        return None

    def delete(self, post_id):
        self.queue.pop(post_id, None)

    def find_live_copy(self, org_id, channel_id, text, after, window_min=120, exclude=None):
        start = dt.datetime.fromisoformat(after.replace("Z", "+00:00")) - dt.timedelta(minutes=10)
        return match_live_copy(list(self.queue.values()), text, start,
                               start + dt.timedelta(minutes=window_min + 10), exclude)

    def mark_sent(self, post_id):
        p = self.queue[post_id]
        p["status"] = "sent"
        p["sentAt"] = p["dueAt"]
        p["externalLink"] = f"https://www.instagram.com/p/DRYRUN{post_id[-6:]}/"

    def metrics(self, post_id):
        p = self.queue[post_id]
        return {"id": post_id, "sentAt": p.get("sentAt"), "externalLink": p.get("externalLink"),
                "metrics": [], "metricsUpdatedAt": None}
