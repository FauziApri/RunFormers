# AGENTS.md

## What this is
Streamlit app (Indonesian UI) that scores running form from a side-view video. MediaPipe PoseLandmarker extracts landmarks, OpenCV draws the skeleton and writes an annotated video, and rule-based certainty factors in `knowledge_base.py` grade posture, foot strike, and arm swing.

## Setup & run
- Requirements file is misspelled and UTF-16 encoded: `pip install -r requirments.txt` (there is no `requirements.txt`, despite `readme.txt`). Read it with `Get-Content -Encoding Unicode`.
- Create a local venv (`python -m venv venv`) and install `pip install -r requirments.txt`; on this machine it runs Python 3.13.2. Then run `.\venv\Scripts\python.exe -m streamlit run app.py` (activation is optional).
- Run from the repo root only. Every resource path (`assets/style.css`, `assets/icons/*`, `models/pose_landmarker_full.task`) is CWD-relative.
- No tests, linter, typechecker, or CI. Verify changes by running the app or this headless smoke test (uses `video/running.mp4`; takes tens of seconds):
  ```powershell
  .\venv\Scripts\python.exe -c "from biomechanics import RunningBiomechanicsAnalyzer; from knowledge_base import evaluate_running_form; m,p=RunningBiomechanicsAnalyzer().process_video('video/running.mp4'); print(m); print(p); print(evaluate_running_form(m))"
  ```

## Code map
- `app.py` — the entire UI. "Pages" are just `st.session_state.page` values (`Beranda` / `Analisis`); there is no `pages/` directory. Styling comes from `assets/style.css`, injected once per run; theme is `.streamlit/config.toml` (dark).
- `biomechanics.py` — `RunningBiomechanicsAnalyzer.process_video(input, progress_callback=None)` returns `(metrics, annotated_video_path)` and reports 0.0–1.0 progress while decoding frames. Metric keys are consumed by `knowledge_base.evaluate_running_form()`; keep the names in sync.
- `knowledge_base.py` — all thresholds and CF logic. Returns `{"postur", "langkah", "lengan"}`, each with `level` ∈ `ideal|warning|danger|neutral`, `status`, `advice`. The UI interpolates `level` into CSS classes, so a new level needs matching `.card-*` / `.badge-*` rules in `assets/style.css`.
- `models/pose_landmarker_full.task` (~9.4 MB) is committed and required; do not regenerate or delete it.
- `video/running.mp4` is a tracked sample, only useful as a test fixture; the app does not reference it.

## Gotchas
- `process_video()` closes the MediaPipe landmarker at the end. Create a fresh analyzer per analysis; a second call on the same instance fails.
- Analysis starts only after the user clicks **Jalankan analisis**; the upload is copied to a temp file stored in `st.session_state.raw_video_path`. The upload/confirm/progress UI is the `render_video_upload` fragment, so the rest of Beranda does not rerun while a video is analyzed. Failures stay on Beranda and keep the file for a retry.
- Uploaded inputs and annotated outputs go to the system temp dir. `app.py` deletes the raw input after a successful run, and deletes both files on "Selesai" or when a different video is uploaded.
- Metrics assume a side-view clip with the full body visible. Facing direction is inferred per frame from toe-vs-heel landmark x positions; thresholds are tuned for that camera setup.
- `get_icon_uri()` accepts a CWD-relative path or a bare icon name resolved under `assets/icons/` as `.svg`, `.png`, or `.webp`.
- Custom CSS depends on Streamlit internals (`data-testid` attributes and `.st-key-*` classes). Preserve widget `key`s (`nav_beranda`, `nav_analisis`) when editing navigation.
- Keep new user-facing copy in Indonesian.
