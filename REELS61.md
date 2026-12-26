# LootStop Reels 6.1: clips with documented rights

6.0 gaming news and tips remain supported. 6.1 adds two independently authored editorial forms:
- gaming_moments: brief commentary on an interesting or funny moment, with optional labeled slow replay.
- trailer_spotlight: original commentary about a game using approved official gameplay visuals or trailer **visual-only** assets; credit the game/studio and link to the official trailer. Don't imply that a screenshot montage is the official trailer.

**Rights gate:** approval and a SHA-256 pin are required for every asset in approved_visuals.json. The registry records the exact source URL, official developer policy or written permission, owner credit, game, commercial editorial scope, format, and no-source-audio requirement. The first registry is restricted to official Dungeon Miner and Tiny Tycoons visual assets. GTA, Warzone, NBA 2K and other footage are not approved by default. A YouTube license label alone is not proof of permission from both the recording owner and the game publisher. Official press materials may not be resold or redistributed as a standalone asset pack, and do not imply endorsement. Separate written approval is required for uses outside the scope of the permission (including promotional use when restricted). Do not download a trailer soundtrack or use protected music. This engine fetches only hash-pinned publisher-approved GIF/PNG visuals; an independently cleared video file must be vetted as silent local bytes before ingesting. Every source is probed and rejected for an audio stream or unexpected stream. The output uses the same verified LJSpeech voice and original quiet synth music.

JSON for date-based reviewed editorial inputs:
- version: "6.1"; kind: "editorial"; review_status: "editorial_reviewed"; edition_id: "lootstop-YYYY-MM-DD"
- format, title, game, sources (title + https URL), scenes (asset registry ID, headline, original narration, speed 0.5..1.2, accent hex; optional replay:true), platforms: youtube title/description and instagram/facebook/tiktok caption.
- 2–12 scenes, 15–95 seconds. Short moments are for discovery; choose >60 seconds if aiming for TikTok Creator Rewards duration eligibility. Length, commercial permissions and original contribution do not guarantee eligibility.
- Each episode must add a specific original joke, explanation, comparison or analysis; no compilation/reposting as primary value. Keep sponsored or store promotion apart from publisher-limited editorial coverage.
- Local private preview uses kind and review_status both "private_preview"; do not commit preview editions or media to the public repository.
- Download official assets only after manual checking, preserve original bytes in secure local cache, and hash before receipt. No raw third-party visual media are checked into GitHub.
- Publication still disabled. After user approves handoff, deduplicate by edition_id per channel, verify artifact hash and exact manifest registry records, credit creators in captions, and only create drafts. Public social publication requires separate approval.

Official sources: https://leverittstudio.com/press/dungeon-miner/ (coverage and platform monetization expressly permitted for creators affiliated with companies too); https://shygekko.dev/press/tiny-tycoons (supplied assets for reporting, review and monetized coverage).
