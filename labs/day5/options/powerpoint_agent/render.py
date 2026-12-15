"""OPTIONAL: render a deck to PDF with LibreOffice, to look at the slides or give page images to a model.

    python tasks.py render-deck ARGS="results/decks/b01-draft.pptx"

Nothing in the PowerPoint option needs this: checks.py checks the template, limits and grounding without
LibreOffice. If LibreOffice is not installed on your laptop, the trainer renders your deck for you.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

CANDIDATES = ["soffice", "libreoffice", r"C:\Program Files\LibreOffice\program\soffice.exe"]


def find_soffice() -> str | None:
    for c in CANDIDATES:
        found = shutil.which(c) or (c if Path(c).is_file() else None)
        if found:
            return found
    return None


def render(deck: Path, out_dir: Path | None = None) -> Path | None:
    soffice = find_soffice()
    if not soffice:
        print("LibreOffice is not installed on this laptop. Nothing is lost: run python tasks.py check-deck for the "
              "automatic checks, and ask the trainer to render the deck if you want to see it.")
        return None
    out_dir = out_dir or deck.parent
    subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(out_dir), str(deck)],
                   check=True, timeout=180, capture_output=True)
    pdf = out_dir / (deck.stem + ".pdf")
    print(f"Rendered {pdf}")
    return pdf


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(0 if render(Path(sys.argv[1])) or not find_soffice() else 1)
