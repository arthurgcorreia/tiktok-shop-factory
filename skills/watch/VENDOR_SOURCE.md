# Vendored /watch Skill

- **Upstream repository:** https://github.com/bradautomates/claude-video
- **License:** MIT License (see `LICENSE` in this directory; Copyright (c) 2026 Bradley Bonanno)
- **Vendored date:** 2026-12-30
- **Local adaptation:** Added `scripts/watch_local.py` so `/watch` runs offline on Linux local video files using `ffmpeg` frame extraction + local `faster-whisper` transcription (zero API key required), outputting a unified timeline (`watch-timeline.md`) and contact sheet for mandatory critical QA review (`qa/watch-review.md`).
