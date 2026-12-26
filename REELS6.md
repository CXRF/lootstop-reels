# LootStop Reels 6.0
This workflow renders 61–95 second original editorial vertical videos and does not publish them to GitHub Releases or any social platform. Old previews use an uncertain voice; the workflow no longer renders with that voice. Historical files and releases are unchanged.

## Editorial input
A reviewed edition is a JSON file at editions/approved/YYYY-MM-DD.json (Puerto Rico date).
- version: "6.0"; kind: "editorial"; edition_id: "lootstop-YYYY-MM-DD"
- title, 4–9 scenes with label, headline, approved visual, color (#RRGGBB), original narration; sources with title and HTTPS URL.
- Supported graphic types: disc, console, inspect, ticket, compare, checklist, controller, timeline, network, headline. All are original shapes, not third-party game footage.
- rights: editorial, graphics, voice, music, external_assets: [], review_status: "editorial_reviewed". Do not mark reviewed until editorial accuracy, permission and originality are checked. The renderer rejects external_assets rather than guessing licensing. No game footage without documented rights and a separately reviewed ingestion implementation.
- platforms: youtube (title, description), instagram, facebook, tiktok (captions), tailored and original.
- Avoid restating feeds and formulaic mass-produced videos. Original analysis and news context are essential. A brief brand mention is preferable to a sales pitch in editorial videos.
- Private previews use kind: "private_preview" and review_status: "private_preview"; run only locally, do not upload to public repo or social media.

Voice: Piper 1.3.0, LJSpeech medium v1.0.0 pinned by SHA-256. Model card: https://huggingface.co/rhasspy/piper-voices/blob/v1.0.0/en/en_US/ljspeech/medium/MODEL_CARD. Piper commercial-use notes: https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md. No third-party voice samples are mixed in. Background audio is original procedural synthesis, with an optional --no-music flag.

The date-based scheduler retains the 1:15 PM AST GitHub cadence. If there is no reviewed edition, it skips without generating or releasing anything. The Buffer handoff checks after 8 PM AST; it must deduplicate by stable edition_id, verify the caption's media SHA-256 and rights manifest, and only prepare private drafts after separate approval. Download the Actions artifact (not a GitHub Release). Public posting is intentionally disabled. YouTube and TikTok can be uploaded manually from the same approved master once reviewed.
