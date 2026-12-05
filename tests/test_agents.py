"""Offline checks for the comment agent and the metrics platform column. Run: python tests/test_agents.py"""
import csv
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rg import comments  # noqa: E402

ok = 0


def check(cond, msg):
    global ok
    assert cond, msg
    ok += 1
    print("ok", msg)


check(comments.classify("love this 🔥") == "praise", "praise is auto-thank")
check(comments.classify("so helpful, thank you!") == "praise", "short thanks is praise")
check(comments.classify("which HEB was this?") == "needs_draft", "questions get a draft")
check(comments.classify("DM us for a collab") == "spam", "promo is spam")
check(comments.classify("my grandma always bought brown eggs because she said they were healthier") == "needs_draft",
      "long comment gets a draft")


class FakeIG:
    def __init__(self):
        self.sent = []

    def me(self):
        return {"username": "realgroceries"}

    def media(self, since):
        return [{"id": "m1", "permalink": "https://www.instagram.com/reel/DgeP71DSQln/", "comments_count": 4}]

    def comments(self, mid):
        return [
            {"id": "c1", "text": "love this 🔥", "username": "a", "timestamp": "2026-12-04T10:00:00+0000"},
            {"id": "c2", "text": "where is this cheaper in Austin?", "username": "b", "timestamp": "2026-12-04T10:01:00+0000"},
            {"id": "c3", "text": "nice", "username": "realgroceries", "timestamp": "2026-12-04T10:02:00+0000"},
            {"id": "c4", "text": "great tip", "username": "c", "timestamp": "2026-12-04T10:03:00+0000",
             "replies": {"data": [{"id": "r1", "username": "realgroceries"}]}},
        ]

    def reply(self, cid, msg):
        self.sent.append((cid, msg))
        return {"id": "r_" + cid}


with tempfile.TemporaryDirectory() as tmp:
    comments.INBOX = Path(tmp)
    ig = FakeIG()
    stats = comments.fetch(live=True, ig=ig)
    inbox = json.loads((Path(tmp) / "comments.json").read_text())
    check(stats["auto_replied"] == 1 and ig.sent[0][0] == "c1", "auto-thanked praise only")
    check(inbox["c2"]["state"] == "needs_draft" and inbox["c2"]["post_id"] == "d01a-egg-labels", "question queued, post matched")
    check("c3" not in inbox and inbox["c4"]["state"] == "answered", "own comments skipped, answered ones kept closed")
    check(all("username" not in v and v["asker"].startswith("u_") for v in inbox.values()), "no usernames stored")
    again = comments.fetch(live=True, ig=ig)
    check(again["new"] == 0 and len(ig.sent) == 1, "second fetch sends nothing new")

    (Path(tmp) / "drafts.json").write_text(json.dumps({"c2": {"reply": "H-E-B SoCo had it at $3.12 on Dec 2.",
                                                             "drafted_at": "2026-12-04T12:00:00Z"}}))
    body = comments.issue_body(inbox, json.loads((Path(tmp) / "drafts.json").read_text()))
    check("<!-- cid:c2 -->" in body and "- [ ] **#1**" in body, "issue lists the draft with a checkbox")
    edited = body.replace("- [ ] **#1**", "- [x] **#1**").replace("$3.12 on Dec 2.", "$3.12 on Dec 2. Prices move!")
    check(comments.parse_ticked(edited) == [("c2", "H-E-B SoCo had it at $3.12 on Dec 2. Prices move!")],
          "ticked item parsed with John's edit")
    sent = comments.send_ticked(False, edited, "john", ig=ig)
    check(sent == ["c2"], "dry-run send marks it sent")
    d = json.loads((Path(tmp) / "drafts.json").read_text())
    check(d["c2"]["state"] == "sent" and "✅" in comments.issue_body(inbox, d), "sent item moves to Sent")
    check(comments.send_ticked(False, edited, "john", ig=ig) == [], "a ticked box never sends twice")

# metrics: old header is upgraded with a platform column
from rg import metrics  # noqa: E402
with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp) / "metrics.csv"
    old = [f for f in metrics.FIELDS if f != "platform"]
    with p.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=old)
        w.writeheader()
        w.writerow({"post_id": "x", "reach": "5"})
    metrics._upgrade_header(p)
    rows = list(csv.DictReader(p.open()))
    check(rows[0]["platform"] == "instagram" and rows[0]["reach"] == "5", "metrics header upgraded")

print(f"\n{ok} checks passed")
