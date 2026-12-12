"""Checks that the translations quote the names openCR itself shows.

    python tools/check_labels.py LANG [PAGE...]

For every name the English page puts in bold or italics that is a text of the interface or an entry of a
list, the translated unit has to contain one of openCR's own translations of it. What is printed has to be
looked at: an English word can be an ordinary word, too. Needs data/interface_texts.tsv and
data/vocab_<lang>.tsv (see README, Field reference).
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from build_field_data import read_tsv  # noqa: E402
from check_translation import english_units  # noqa: E402
from translations import file_to_title, read_translation  # noqa: E402

APP_LANG = {"es": "spa", "de": "deu", "fr": "fra", "it": "ita"}
NAME_RE = re.compile(r"'''([^'\[\]]+(?:'[^'\[\]]+)*)'''|''([^'\[\]]+(?:'[^'\[\]]+)*)''")


def norm(s):
    s = re.sub(r"'{2,}", "", s.replace("’", "'").replace("&#39;", "'").replace(" ", " "))
    return " ".join(s.lower().split()).strip(" :.!?*;,–—")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2 or sys.argv[1] not in APP_LANG:
        sys.exit(__doc__)
    lang, only = sys.argv[1], sys.argv[2:]
    app, names, found = APP_LANG[lang], {}, 0
    for r in read_tsv(ROOT / "data/interface_texts.tsv"):
        if r["eng"].strip() and r[app].strip():
            names.setdefault(norm(r["eng"]), set()).add(norm(r[app]))
    other = {(r["vocab"], r["id"]): r["label"] for r in read_tsv(ROOT / f"data/vocab_{app}.tsv")}
    for r in read_tsv(ROOT / "data/vocab_eng.tsv"):
        text = other.get((r["vocab"], r["id"]), "")
        if r["label"].strip() and text.strip():
            names.setdefault(norm(r["label"]), set()).add(norm(text))
    for path in sorted((ROOT / "translations" / lang).glob("*.wiki")):
        title = file_to_title(path)
        if only and title not in only:
            continue
        local = read_translation(path)
        for unit, english in (english_units(title) or {}).items():
            text, seen = norm(local.get(unit, "")), set()
            for m in NAME_RE.finditer(english):
                name = norm(m.group(1) or m.group(2))
                if text and name in names and name not in seen and not any(t in text for t in names[name]):
                    found += 1
                    print(f'{title} T:{unit}: "{name}" is ' + " | ".join(sorted(names[name])[:4]))
                seen.add(name)
    print(f"{found} names to look at [{lang}]")


if __name__ == "__main__":
    main()
