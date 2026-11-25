"""Rebuild prompts/0*.md from prompts-src/ and the shared co-working rules.

Usage (from the repository root):  python prompts-src/build.py

Each source file contains the line {{COWORKING_RULES}} exactly once. It is
replaced with everything from "## How we work together" to the end of
prompts/_SHARED-coworking-rules.md, so every prompt carries identical rules.
"""
from pathlib import Path

root = Path(__file__).resolve().parent.parent
shared = (root / "prompts" / "_SHARED-coworking-rules.md").read_text(encoding="utf-8")
block = shared[shared.index("## How we work together"):].rstrip() + "\n"

for src in sorted((root / "prompts-src").glob("0*.md")):
    text = src.read_text(encoding="utf-8")
    if text.count("{{COWORKING_RULES}}") != 1:
        raise SystemExit(f"{src.name}: expected exactly one {{{{COWORKING_RULES}}}} line")
    out = root / "prompts" / src.name
    out.write_text(text.replace("{{COWORKING_RULES}}\n", block), encoding="utf-8")
    print(f"built {out.relative_to(root)}")

# The website's Field Guide page is the repo's Field Guide with a short intro.
guide = (root / "reference" / "FIELD-GUIDE.md").read_text(encoding="utf-8")
body = guide.split("\n", 1)[1].lstrip("\n")  # drop the file's own title line
page = (
    "# Field Guide: Keeping Your Setup Safe and Working\n\n"
    "> This page is the same as `reference/FIELD-GUIDE.md` in the GitHub\n"
    "> repository. Every prompt tells your AI agent to read it. If your agent\n"
    "> says it can't open the link, copy this whole page and paste it in.\n"
    "> **Something stopped working?** Paste this into your agent: *\"Something\n"
    "> in my AI setup stopped working. Read the Field Guide, starting with\n"
    "> FG-13, interview me, and help me fix it step by step.\"*\n\n"
    "[BUTTON: Open the Field Guide on GitHub → https://github.com/"
    "nicholaschaycomas-lab/BA-Agents/blob/HEAD/reference/FIELD-GUIDE.md]\n\n"
    + body
)
out = root / "site-pages" / "09-field-guide.md"
out.write_text(page, encoding="utf-8")
print(f"built {out.relative_to(root)}")
