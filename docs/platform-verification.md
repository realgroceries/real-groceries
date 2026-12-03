# Platform verification (checked 2026-12-02, America/Chicago)

## Decision
Publish through **Buffer's API** (personal API key, Essentials plan, 1 Instagram channel). It covers every format and flag we plan to use. Direct Meta Graph API stays as a documented fallback.

## Buffer API (developers.buffer.com, read 2026-12-02)
- GraphQL at api.buffer.com, Bearer token. `createPost` with `schedulingType: automatic`, `mode: customScheduled`, `dueAt` (UTC ISO). Status lifecycle: scheduled -> sent | error. Source: /guides/posts-and-scheduling.md
- Instagram metadata (`InstagramPostMetadataInput`): `type` (post/story/reel), `shouldShareToFeed`, `isAiGenerated`, `firstComment`, `collaborators`, `trialReelGraduationStrategy`. Source: /reference.md
- Video thumbnail: `assets[].video.metadata.thumbnailOffset` (ms). No custom cover upload through the API, so the designed cover is baked into the opening frames and the offset points at it. Source: /examples/create-video-post.md
- Media must be hosted at a stable public HTTPS URL until publish time; no upload endpoint. Source: /guides/hosting-media.md
- `saveToDraft: true` creates a draft (used for dry runs and approval holds). Source: /examples/create-draft-post.md
- Post metrics need a personal API key: reach, impressions, views, shares, saves, follows, averageTimeWatched, totalTimeWatched, likes/reactions, comments. Source: /guides/post-metrics.md, /reference.md
- Rate limits (Essentials): 450 / 15 min, 1,800 / 24 h, 3,000 per channel per 30 days. Source: /guides/api-limits.md
- Pricing: Free $0 (3 channels, 10 scheduled posts per channel, API 1,000 req/channel/mo). Essentials $6/channel/mo monthly ($5 yearly). Source: buffer.com/pricing.md

## Buffer help center (read 2026-12-02)
- Auto-publish needs an Instagram Business or Creator account. Personal accounts are notification-only.
- Reels: 3 s to 15 min, 4:5 to 9:16, max 1920 px wide, 300 MB; H.264 MP4 recommended.
- Forced to manual (notification): Instagram music, product tags, topics, story stickers. We use embedded original audio, so Reels stay automatic.
- Help center pages conflict on mixed image+video carousels. Our carousels are image-only, so this doesn't matter.
- Buffer limit: 50 posts per 24 h per Instagram account.
- Sources: support.buffer.com/en-us/articles/using-instagram-with-buffer-YSjg2dXFV8 , .../scheduling-instagram-posts-reels-stories-and-notifications-3XA98S9Q5p

## Meta Instagram Platform content publishing (page updated Oct 20, 2026)
- Publishes single images, videos, Reels (`media_type=REELS`) and carousels (up to 20 items, carousel counts as one post) on professional accounts.
- `is_ai_generated=true` gives the AI self-disclosure. For carousels, set it on the parent container only.
- Containers expire after 24 h; poll status no more than once a minute for 5 minutes.
- Publishing limit: page states 100 API posts per 24 h in one place and 50 in another. Either is far above our 2 to 3.
- Media must be on a public server.
- Source: developers.facebook.com/docs/instagram-platform/content-publishing/

## AI disclosure policy
- Instagram "AI-generated profile" label (Aug 31, 2026) applies to profiles featuring an AI-generated person. Real Groceries uses no AI persona, so the profile label does not apply. Sources: techcrunch.com/2026/08/31/instagram-puts-new-limits-on-undisclosed-ai-profiles/ , creators.instagram.com/blog/ai-generated-profile-label/
- Our choice: set `isAiGenerated: true` on every Reel with AI narration, and note "AI voice" in the caption. Conservative, and the flag is supported by both Buffer and Meta. ASSUMPTION: Meta does not state that AI narration alone requires the flag.
