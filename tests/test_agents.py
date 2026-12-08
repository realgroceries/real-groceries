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

    def private_reply(self, cid, text):
        self.dms = getattr(self, "dms", []) + [(cid, text)]
        if getattr(self, "dm_refused", False):
            raise comments.IGError(403, {"code": 10, "message": "no messaging"})
        return {"message_id": "m"}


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

# keyword comments: MAP/GUIDE get a DM plus a public reply; refused DM falls back to the link in public
kws = comments.keywords({"keywords": {"MAP": {"dm": "map dm", "public": "sent!", "fallback": "map link"},
                                      "LINK": {"same_as": "MAP"}}})
check(comments.keyword_of("MAP", kws) == "MAP" and comments.keyword_of("map please 🙏", kws) == "MAP",
      "MAP keyword matched in short comments")
check(comments.keyword_of("link", kws) == "LINK" and comments.keyword_of("Guide", kws) is None, "alias works, unknown ignored")
check(comments.keyword_of("is there a farmers market map for round rock or do you only do austin", kws) is None,
      "long comments that mention map are drafts, not keyword asks")
check(comments.classify("Map!", kws) == "keyword", "classify sees the keyword")
check(comments.classify("guide") == "keyword", "GUIDE still works with the repo config")


class KwIG(FakeIG):
    def comments(self, mid):
        return [{"id": "k1", "text": "MAP", "username": "d", "timestamp": "2026-12-08T10:00:00+0000"}]


with tempfile.TemporaryDirectory() as tmp:
    comments.INBOX = Path(tmp)
    ig = KwIG()
    st = comments.fetch(live=True, ig=ig, kws=kws)
    rec = json.loads((Path(tmp) / "comments.json").read_text())["k1"]
    check(st["dm_sent"] == 1 and ig.dms == [("k1", "map dm")] and ig.sent == [("k1", "sent!")], "DM + public reply")
    check(rec["keyword"] == "MAP" and rec["dm"] == "sent", "keyword recorded")
with tempfile.TemporaryDirectory() as tmp:
    comments.INBOX = Path(tmp)
    ig = KwIG()
    ig.dm_refused = True
    st = comments.fetch(live=True, ig=ig, kws=kws)
    check(st["dm_failed"] == 1 and ig.sent == [("k1", "map link")], "refused DM falls back to a public link reply")


class CtaIG(FakeIG):
    def __init__(self):
        super().__init__()
        self.posted = []

    def media(self, since):
        return [{"id": "old", "permalink": "p1", "caption": "Eggs.\n\nFollow for more."},
                {"id": "new", "permalink": "p2", "caption": "Eggs.\n\nComment MAP and we'll DM you the link."}]

    def comment(self, mid, msg):
        self.posted.append((mid, msg))
        return {"id": "c_" + mid}


with tempfile.TemporaryDirectory() as tmp:
    comments.INBOX = Path(tmp)
    ig = CtaIG()
    check(comments.cta_old_posts(True, ig, "Comment MAP") == ["old"] and ig.posted == [("old", "Comment MAP")],
          "CTA comment only on posts without one")
    check(comments.cta_old_posts(True, ig, "Comment MAP") == [], "never comments twice")

# captions: "Comment X to receive Y" is the first line on Instagram and TikTok (John, Dec 8 2026)
from rg import pipeline, publisher  # noqa: E402
cfg = {"link_cta": {"enabled": True, "default_keyword": "MAP", "guide_when": "[$¢]",
                    "assets": {"MAP": "our free map", "GUIDE": "our free guide"},
                    "ig_suffix": "It's also the link in our bio.", "tiktok_suffix": ""}}
base = {"caption": "Body.", "cta": "Follow for more.", "format": "carousel"}
cap = pipeline.caption_text(base, "essentials", pipeline.link_cta(cfg, base))
check(cap.startswith("Comment MAP to receive our free map. It's also the link in our bio.\n\nBody."), "IG first line")
check(pipeline.keyword_line(cfg, base, "tiktok") == "Comment MAP to receive our free map.", "TikTok line has no bio claim")
check(pipeline.cta_keyword(cfg, dict(base, caption="Eggs $2.98")) == "GUIDE", "price posts offer the GUIDE")
check(pipeline.cta_keyword(cfg, dict(base, caption="Eggs $2.98", cta_keyword="MAP")) == "MAP", "post can pick")
g = dict(base, cta="Comment GUIDE and we'll reply with our free guide.")
cap = pipeline.caption_text(g, "essentials", pipeline.link_cta(cfg, g))
check(cap.startswith("Comment GUIDE") and cap.count("GUIDE") == 1, "old GUIDE ask folded into the first line")
check(pipeline.link_cta(cfg, dict(base, link_cta=False)) == "" and pipeline.link_cta({}, base) == "", "opt out / off")
myth = dict(base, slides=[{"type": "myth_fact"}])
cap = pipeline.caption_text(myth, "essentials", pipeline.link_cta(cfg, myth))
check(cap.startswith("Comment MAP") and "TRUE or FALSE" in cap, "true/false line kept")
reel = dict(base, format="reel", ai_voice=True)
check("AI voice" not in pipeline.caption_text(reel, "essentials"), "no AI-voice line in IG captions")
check(pipeline.ig_metadata(reel, True)["instagram"]["isAiGenerated"], "IG AI label still set on Reels")
man = {"caption": pipeline.caption_text(reel, "essentials", pipeline.link_cta(cfg, reel)), "format": "reel",
       "ai_voice": True, "hook": {"screen": "Hook"}, "cta": "Follow for more.\nComment MAP and we'll DM you",
       "keyword_line": pipeline.link_cta(cfg, reel), "keyword_line_tiktok": pipeline.keyword_line(cfg, reel, "tiktok")}
tt = publisher.tiktok_text(man)
check(tt.startswith("Comment MAP to receive our free map.\n\nHook") and "bio" not in tt and "AI voice" not in tt
      and tt.count("Comment MAP") == 1 and "Body." in tt, "TikTok caption: keyword line first, no AI line, no bio claim")
own = publisher.tiktok_text(dict(man, tiktok_text="Weekend list"))
check(own == "Comment MAP to receive our free map.\n\nWeekend list", "custom TikTok text also opens with it")
m_reel = dict(man, media={})
check(pipeline._tiktok_payload(m_reel, ["u"], {})[2]["tiktok"]["isAiGenerated"] is False
      and pipeline._tiktok_payload(m_reel, ["u"], {"tiktok_ai_label": True})[2]["tiktok"]["isAiGenerated"] is True,
      "TikTok AI label off unless tiktok_ai_label is true")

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
