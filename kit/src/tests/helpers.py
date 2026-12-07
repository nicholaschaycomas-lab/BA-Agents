"""Test helpers: a throwaway AI-Tools root and AI-Workspace built from the synthetic fixtures."""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
FIXTURES = APP / "fixtures"


def make_pdf(pages: list[str]) -> bytes:
    """A minimal, valid text PDF (Helvetica, one line per text operator). Enough for pypdf to extract."""
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids = []
    for text in pages:
        lines = []
        y = 760
        for ln in text.splitlines():
            safe = ln.encode("latin-1", "replace").decode("latin-1").replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            lines.append(f"BT /F1 10 Tf 50 {y} Td ({safe}) Tj ET")
            y -= 14
        stream = "\n".join(lines)
        objs.append(f"<< /Length {len(stream.encode('latin-1'))} >>\nstream\n{stream}\nendstream")
        content_id = len(objs)
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents {content_id} 0 R >>")
        kids.append(len(objs))
    objs[1] = f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in kids)}] /Count {len(kids)} >>"
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)


class KitTestCase(unittest.TestCase):
    """Each test gets its own AI-Tools root, home folder and AI-Workspace."""

    settings_extra: dict = {}

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="aikit-"))
        self.root = self.tmp / "AI-Tools"
        self.home = self.tmp / "home"
        self.ws = self.tmp / "OneDrive" / "AI-Workspace"
        self.root.mkdir()
        self.home.mkdir()
        self._env = {k: os.environ.get(k) for k in ("AITOOLS_ROOT", "AITOOLS_HOME", "CODEX_HOME")}
        os.environ["AITOOLS_ROOT"] = str(self.root)
        os.environ["AITOOLS_HOME"] = str(self.home)
        os.environ.pop("CODEX_HOME", None)
        shutil.copytree(APP / "templates" / "workspace", self.ws)
        for sub in ("email", "texts", "calls", "calendar", "transcripts", "documents"):
            (self.ws / "raw" / sub).mkdir(parents=True, exist_ok=True)
        settings = {"workspace": str(self.ws), "apps": ["claude", "codex"], "primary_app": "claude",
                    "user_name": "Test BA",
                    "phone": {"personal_numbers": ["+1 555 999 0000"], "personal_contacts": []},
                    "features": {"discipline_screen": True}}
        settings.update(self.settings_extra)
        (self.root / "config").mkdir()
        (self.root / "config" / "settings.json").write_text(json.dumps(settings), encoding="utf-8")

    def tearDown(self):
        for k, v in self._env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.tmp, ignore_errors=True)

    def add_documents(self, as_pdf: bool = True) -> None:
        for src in (FIXTURES / "documents").rglob("*.txt"):
            dst_dir = self.ws / "raw" / "documents" / src.parent.name
            dst_dir.mkdir(parents=True, exist_ok=True)
            text = src.read_text(encoding="utf-8")
            if as_pdf:
                (dst_dir / (src.stem + ".pdf")).write_bytes(make_pdf(text.split("\f")))
            else:
                shutil.copy2(src, dst_dir / src.name)

    def add_comms(self) -> None:
        for sub in ("email", "texts", "calls", "transcripts"):
            shutil.copytree(FIXTURES / sub, self.ws / "raw" / sub, dirs_exist_ok=True)
        # captions ship as .vtt.txt (the kit's file-type allowlist has no .vtt); restore the real extension
        for p in (self.ws / "raw" / "transcripts").glob("*.vtt.txt"):
            p.rename(p.with_name(p.name[:-4]))
        # phone files changed in the last two minutes wait for the next run; make the fixtures look settled
        for sub in ("texts", "calls"):
            for p in (self.ws / "raw" / sub).rglob("*"):
                os.utime(p, (1_700_000_000, 1_700_000_000))
