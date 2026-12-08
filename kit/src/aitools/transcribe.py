"""Optional transcription with faster-whisper (local; nothing leaves the PC).

Installed only when the user turns on the transcription feature. The model is
fetched at setup at the revision and hashes pinned in models.lock.
"""
from __future__ import annotations

import os
from pathlib import Path

from .common import LEAD_NOTE, now

MODEL_REPO = "Systran/faster-distil-whisper-large-v3"


_MODEL = None


def _model():
    """Load the 1.5 GB model once per run, not once per recording."""
    global _MODEL
    if _MODEL is None:
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        from faster_whisper import WhisperModel

        _MODEL = WhisperModel(MODEL_REPO, device="cpu", compute_type="int8")
    return _MODEL


def transcribe(path: Path) -> Path:
    model = _model()
    segments, _info = model.transcribe(str(path), vad_filter=True)
    lines = [f"<!-- transcript of {path.name}, {now().date().isoformat()}, faster-whisper. {LEAD_NOTE} -->"]
    for s in segments:
        m, sec = divmod(int(s.start), 60)
        lines.append(f"[{m:02d}:{sec:02d}] {s.text.strip()}")
    out = path.with_suffix(".txt")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out
