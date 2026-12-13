"""Checks translation files against the English pages, without the wiki.

    python tools/check_translation.py LANG [FILE...]

For every page in translations/LANG (or the files named) it reports
- units that are missing, unknown or empty;
- wiki markup that differs from the English unit (links, bold, tables, lists, headings);
- links that do not go to the page in the same language, or to a page or heading that does not exist;
- a web address of the English unit that is missing (open.cr pages may be given in the page's language);
- a unit that is still word for word the English text.

Exit code 1 if anything was found.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from translations import file_to_title, read_translation, title_to_file  # noqa: E402

COUNTS = ("{{", "}}", "{|", "|}", "\n|-", "\n*", "\n#", "<br />", "'''")
LINK_RE = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]*))?\]\]")
HEAD_RE = re.compile(r"^(=+)\s*(.+?)\s*\1\s*$", re.M)
SPAN_RE = re.compile(r'id="([^"]+)"')
URL_RE = re.compile(r"https?://[^\s\]|<]+")


def english_units(title):
    """Unit id -> text of the English page, from its <translate> blocks."""
    path = ROOT / "pages" / title_to_file(title)
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8")
    # The wiki writes the marker of a unit that is only a heading after it, on the same line.
    text = re.sub(r"^(=+ .+ =+) (<!--T:\d+-->)$", r"\2\n\1", text, flags=re.M)
    units = {}
    for block in re.findall(r"<translate>(.*?)</translate>", text, re.S):
        for part in re.split(r"(?=<!--T:\d+-->)", block):
            m = re.match(r"<!--T:(\d+)-->\s*(.*)", part, re.S)
            if m:
                units[m.group(1)] = m.group(2).strip()
    return units


def anchors(text):
    found = {re.sub(r"'{2,}|<[^>]+>", "", h).strip() for _, h in HEAD_RE.findall(text)}
    return {a.replace("_", " ") for a in found | set(SPAN_RE.findall(text))}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    lang = sys.argv[1]
    folder = ROOT / "translations" / lang
    files = [folder / Path(f).name for f in sys.argv[2:]] or sorted(folder.glob("*.wiki"))
    everything = {file_to_title(f): read_translation(f) for f in folder.glob("*.wiki")}
    heads = {t: anchors("\n".join(u.values())) for t, u in everything.items()}
    translatable = {file_to_title(p) for p in (ROOT / "pages").glob("*.wiki") if "<translate>" in p.read_text(encoding="utf-8")}
    found = 0

    def say(title, unit, what):
        nonlocal found
        found += 1
        print(f"{title} T:{unit}: {what}")

    for f in files:
        title = file_to_title(f)
        english = english_units(title)
        if english is None:
            say(title, "-", "no such English page")
            continue
        local = read_translation(f)
        if not title.startswith("Template:") and not local.get("Page_display_title"):
            say(title, "-", "no Page display title")
        for unit in english:
            if not local.get(unit):
                say(title, unit, "missing")
        for unit, text in local.items():
            if unit == "Page_display_title":
                continue
            if unit not in english:
                say(title, unit, "not in the English page")
                continue
            source = english[unit]
            for mark in COUNTS:
                a, b = ("\n" + source).count(mark), ("\n" + text).count(mark)
                if a != b:
                    say(title, unit, f"{mark.strip()!r} {b} times, English {a}")
            if len(HEAD_RE.findall(source)) != len(HEAD_RE.findall(text)):
                say(title, unit, "number of headings differs")
            if len(LINK_RE.findall(source)) != len(LINK_RE.findall(text)):
                say(title, unit, f"{len(LINK_RE.findall(text))} links, English {len(LINK_RE.findall(source))}")
            for target, _ in LINK_RE.findall(text):
                page, _, anchor = target.partition("#")
                page = page.strip().lstrip(":")
                if page.startswith("/") or page.startswith("Special:"):
                    continue
                name = title
                if page:
                    name = page[: -len(lang) - 1] if page.endswith("/" + lang) else page
                    if name in translatable and not page.endswith("/" + lang):
                        say(title, unit, f"link to the English page: {target}")
                    if not (ROOT / "pages" / title_to_file(name)).exists():
                        say(title, unit, f"link to a page that does not exist: {target}")
                if anchor and name in heads and anchor.replace("_", " ") not in heads[name]:
                    say(title, unit, f"no such heading: {target}")
            urls = set(URL_RE.findall(text))
            for url in URL_RE.findall(source):
                if url not in urls and "open.cr/" not in url and "open.cr" != url.split("//")[1] and "enriquebrinkmann" not in url:
                    say(title, unit, f"web address missing: {url}")
            if text == source and len(text) > 40:
                say(title, unit, "still the English text")
    print(f"{found} findings in {len(files)} files [{lang}]")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
