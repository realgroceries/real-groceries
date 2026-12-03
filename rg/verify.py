"""Claim verification gate.

Every material claim in a post carries a type and at least one source with a URL,
the date it was checked, and the evidence seen. This module decides whether a
post may be scheduled, must be swapped for an evergreen post, or must wait for
John's approval.

Rules (from the brief):
- price: needs a dated source no older than max_price_age_days.
- availability (in stock, at market this Saturday): needs a source from a
  market organizer, farm or vendor dated within max_availability_age_days.
  A retailer product listing alone never counts.
- health: needs an authoritative domain.
- practice (how animals are raised): needs a source that documents the specific
  farm's practice, never a generic brand claim; footage needs approval.
- definition / general: needs a URL and a checked date.
Nothing is ever invented: a claim with no source fails.
"""
from __future__ import annotations

import datetime as dt
from urllib.parse import urlparse

import yaml

from .config import DATA

APPROVALS = DATA / "approvals.yaml"

LISTING_KINDS = {"retailer_listing", "product_page"}
AVAILABILITY_KINDS = {"market_organizer", "farm_storefront", "vendor_post", "seller_confirmation"}


class Result:
    def __init__(self):
        self.errors: list[str] = []
        self.needs_approval: list[str] = []

    @property
    def ok(self) -> bool:
        return not self.errors and not self.needs_approval

    @property
    def status(self) -> str:
        if self.needs_approval:
            return "needs_approval"
        return "ok" if not self.errors else "failed"

    def as_dict(self):
        return {"status": self.status, "errors": self.errors, "needs_approval": self.needs_approval}


def _domain_ok(url: str, allowed: list[str]) -> bool:
    host = urlparse(url).hostname or ""
    return any(host == d or host.endswith("." + d) for d in allowed)


def _age_days(checked: str, today: dt.date) -> float:
    d = dt.date.fromisoformat(str(checked)[:10])
    return (today - d).days


def load_approvals() -> dict:
    if not APPROVALS.exists():
        return {}
    return yaml.safe_load(APPROVALS.read_text()) or {}


def footage_approved(post: dict) -> tuple[bool, str]:
    """Footage needs John's explicit approval plus documented provenance."""
    entry = load_approvals().get(post["id"])
    if not entry:
        return False, "no approval entry in data/approvals.yaml"
    required = ["approved_by", "approved_at", "footage_source", "location", "recorded_on", "permission"]
    missing = [k for k in required if not entry.get(k)]
    if missing:
        return False, f"approval entry missing {', '.join(missing)}"
    if entry.get("approved") is not True:
        return False, "approval entry not marked approved: true"
    return True, "approved"


def check(post: dict, cfg: dict, today: dt.date | None = None) -> Result:
    today = today or dt.date.today()
    r = Result()
    if post.get("verification_gaps"):
        for g in post["verification_gaps"]:
            r.errors.append(f"open verification gap: {g}")
    if post.get("requires_footage_approval"):
        ok, why = footage_approved(post)
        if not ok:
            r.needs_approval.append(f"footage approval: {why}")
    claims = post.get("claims") or []
    if not claims:
        r.errors.append("post has no claims listed; every post needs at least one sourced claim")
    for c in claims:
        cid = c.get("id", "?")
        srcs = c.get("sources") or []
        if not srcs:
            r.errors.append(f"{cid}: no source")
            continue
        for s in srcs:
            if not s.get("url") or not s.get("checked"):
                r.errors.append(f"{cid}: source missing url or checked date")
        ctype = c.get("type", "general")
        dated = [s for s in srcs if s.get("checked")]
        if not dated:
            continue
        newest = min(_age_days(s["checked"], today) for s in dated)
        if ctype == "price" and newest > cfg["max_price_age_days"]:
            r.errors.append(f"{cid}: price evidence is {newest} days old (max {cfg['max_price_age_days']})")
        if ctype == "availability":
            good = [s for s in dated if s.get("kind") in AVAILABILITY_KINDS
                    and _age_days(s["checked"], today) <= cfg["max_availability_age_days"]]
            if not good:
                kinds = {s.get("kind") for s in srcs}
                why = "only a product listing" if kinds <= LISTING_KINDS else "no fresh organizer, farm or seller source"
                r.errors.append(f"{cid}: availability not established ({why})")
        if ctype == "health":
            if not any(_domain_ok(s["url"], cfg["authoritative_domains"]) for s in srcs):
                r.errors.append(f"{cid}: health claim lacks an authoritative source")
        if ctype == "practice":
            if not any(s.get("kind") in {"farm_documentation", "certifier_audit", "seller_confirmation", "standard"}
                       for s in srcs):
                r.errors.append(f"{cid}: practice claim lacks farm documentation, audit, or standard")
    return r
