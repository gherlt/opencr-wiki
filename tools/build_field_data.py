"""Reads the working files of the field reference: TSV files and the field notes (docs/tooltips/*.md)."""
import csv
import re
from collections import defaultdict
from pathlib import Path


TOOLTIP_TABLE_RE = re.compile(r"^## Table `([^`]+)`")
COLUMN_CELL_RE = re.compile(r"^`[^`]+`(?:\s*(?:,|/|&|and|or)?\s*`[^`]+`)*$")


def read_tsv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def parse_tooltips(folder):
    """table -> column -> (display label, tooltip, notes) from the markdown tables."""
    notes = defaultdict(dict)
    for md in sorted(Path(folder).glob("*.md")):
        table = None
        for line in md.read_text(encoding="utf-8").splitlines():
            m = TOOLTIP_TABLE_RE.match(line)
            if m:
                table = m.group(1)
                continue
            if line.startswith("## "):
                table = None
            if not line.startswith("|") or line.startswith("|---"):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            for i, cell in enumerate(cells):
                cols = re.findall(r"`([^`]+)`", cell)
                if cols and COLUMN_CELL_RE.match(cell) and i + 1 < len(cells):
                    label = cells[i - 1] if i > 0 else ""
                    tooltip = cells[i + 1]
                    rest = cells[i + 2] if i + 2 < len(cells) else ""
                    # The master-table sections of objects.md have no table header
                    # of their own; "objects" is the default there.
                    t = table or (md.stem if md.stem != "base-tables" else None)
                    if t:
                        for col in cols:
                            # Notes describing several columns at once are not
                            # reliable per column (e.g. a note on the month of a
                            # day/month/year group); keep them only for one.
                            notes[t].setdefault(col, (label, tooltip, rest if len(cols) == 1 else ""))
                    break
    return notes
