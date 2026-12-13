"""Generates the pages of the field reference, in English and in the languages of the wiki.

    python tools/gen_field_reference.py DATA_DIR TOOLTIPS_DIR PAGE [LANG]
    python tools/gen_field_reference.py DATA_DIR TOOLTIPS_DIR all [LANG]
    python tools/gen_field_reference.py DATA_DIR TOOLTIPS_DIR texts > texts.tsv

DATA_DIR      columns.tsv, fks.tsv, field_labels.tsv, interface_texts.tsv, vocab_<lang>.tsv and the
              value subset files (never committed)
TOOLTIPS_DIR  docs/tooltips of the (private) application repository: the field notes (*.md),
              wiki-reference.json, which says which tables make up each page, and translations/<lang>.tsv
PAGE          a page name from wiki-reference.json, e.g. "Objects", or "Base tables": every
              vocabulary used by a field of any page; "all" writes all of them
LANG          en (default), es, de, fr, it
texts         prints every English text that has to be translated, with its key

A section of wiki-reference.json has a heading ("title", a text key of the interface), and may name
fields ("labels": text keys), show only some ("only") or leave some out ("skip"), fix the input ("kinds"),
the offered entries ("value_ids"), what is required or not ("required", "optional"), an introduction
("intro") or, where one table is shown twice, other descriptions ("variant"). Fields without a name on
the screen are left out. The pages show only the names editors see, never table or column names.

Specialist words link to their explanation: under each heading the first mention of every term that the guide
page of the form links too (TERMS in link_terms.py). A word is linked only where the English text of the same
field names the term: in German, "Tag" is a keyword, but also a day.

Writes pages/Field_reference--PAGE.wiki, for a language pages/Field_reference--PAGE--LANG.wiki.
"""
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from build_field_data import parse_tooltips, read_tsv  # noqa: E402
from link_terms import TERMS, plain_match  # noqa: E402

INLINE_VALUES = 30          # vocabularies up to this size are listed in full on entity pages
BASE = "Base tables"
APP_LANG = {"en": "eng", "es": "spa", "de": "deu", "fr": "fra", "it": "ita"}
LANG_NAMES = {"en": "English", "es": "Español", "de": "Deutsch", "fr": "Français", "it": "Italiano"}
NOTE_FK_RE = re.compile(r"FK\s*→\s*`([A-Za-z_]+)(?:\.[A-Za-z_]+)?`")

# The texts of the pages themselves. {…} are filled in; [[…]] links are put into the page's language.
UI = {
    "ui.intro": "Every field of the [[{guide}]] forms, under the headings of the page. Fields are named as in the forms. Fields that openCR fills in by itself (who created or changed an entry, and when) are not listed.",
    "ui.input": "'''Input:''' ''text'', ''long text'', ''number'', ''date'', ''tick box'', ''list'' (choose from a fixed list) or a link to another record. '''Required''' fields must be filled in before saving. Long lists are shown on the [[Field reference/Base tables|Base tables]] page.",
    "ui.glossary": "'''You do not know a word?''' Under each heading, the first mention of a specialist word is a link to its explanation. See also the [[Glossary]].",
    "ui.languages": "Other languages:",
    "ui.field": "Field",
    "ui.meaning": "Meaning",
    "ui.kind": "Input",
    "ui.values": "Values",
    "ui.required": "required",
    "ui.entries_see": "{n} entries, see {link}",
    "ui.see_also": "See also",
    "ui.see_guide": "[[{guide}]]: how these forms are used",
    "ui.see_base": "[[Field reference/Base tables|Base tables]]: the shared lists behind the dropdowns",
    "ui.see_reference": "[[Field reference]]",
    "ui.see_structure": "[[How openCR is structured]]",
    "ui.base_title": "Base tables",
    "ui.base_intro": "Base tables are the shared lists behind the dropdowns of the forms: object types, materials, qualifiers, countries, languages, types of relations and many more. They are shared by all catalogues and translated into the interface languages. Because a change affects every catalogue, new entries are best agreed with the platform administrator.",
    "ui.base_intro2": "Each list below names the fields that use it. Some fields offer only part of a list; the field reference of the form shows exactly which entries.",
    "ui.edit_heading": "Changing and deleting entries",
    "ui.edit_1": "The lists are edited under ''Dashboard'' → '''Lookup tables''', by the platform administrator. Clicking an entry opens it with its fields and its translations.",
    "ui.edit_2": "'''An entry that is still in use cannot be deleted.''' The button '''Delete record''' appears only when no record uses the entry any more. While it is in use, a yellow box at the bottom of the page names each kind of record and field that still uses the entry, with the number of rows and links to up to ten of these records.",
    "ui.edit_3": "To delete the entry, change each of these records to another entry or clear the field, then reload the page. ''Delete record'' removes the entry together with all its translations, after two confirmations. When an entry is used by many records, it is usually better to keep it.",
    "ui.overview": "Overview",
    "ui.used_in": "Used in:",
    "ui.entries": "{n} entries:",
    "kind.text": "text",
    "kind.long text": "long text",
    "kind.number": "number",
    "kind.date": "date",
    "kind.month": "month (1 to 12)",
    "kind.tick box": "tick box",
    "kind.list": "list",
    "kind.link": "link to {what}",
}


# "Record" and "draft" stand in half of all descriptions in their everyday sense; "record" is linked once, at the top.
RECORD_WORDS = ("Glossary#Record", "Building a catalogue raisonné#From draft to publication")
# A narrower English word where the usual one has a second meaning: an "agent" in a sale is a broker.
NARROWER = {"Glossary#Agent": r"agents"}


def base_of(table):
    return re.sub(r"_text$", "", table)


class Reference:
    def __init__(self, data_dir, tooltips_dir, lang="en"):
        self.data, tips_dir, self.lang = Path(data_dir), Path(tooltips_dir), lang
        self.app = APP_LANG[lang]
        self.config = json.load(open(tips_dir / "wiki-reference.json", encoding="utf-8"))
        self.automatic = {c.lower() for c in self.config["automatic_columns"]}
        self.entity = set(self.config["entity_tables"])
        self.cols = defaultdict(dict)
        for r in read_tsv(self.data / "columns.tsv"):
            self.cols[r["TABLE_NAME"]][r["COLUMN_NAME"]] = r
        self.fks = {(r["TABLE_NAME"], r["COLUMN_NAME"]): r["REFERENCED_TABLE_NAME"] for r in read_tsv(self.data / "fks.tsv")}
        self.names = defaultdict(dict)
        for r in read_tsv(self.data / "field_labels.tsv"):
            self.names[r["table"]][r["column"]] = r
        self.screen = {r["key"]: r for r in read_tsv(self.data / "interface_texts.tsv")}
        self.vocab = defaultdict(list)
        english = {(r["vocab"], r["id"]): r["label"].strip() for r in read_tsv(self.data / "vocab_eng.tsv")}
        for r in read_tsv(self.data / f"vocab_{self.app}.tsv"):
            self.vocab[r["vocab"]].append((r["id"], r["label"].strip() or english.get((r["vocab"], r["id"]), "")))
        self.system = {r["id"] for r in read_tsv(self.data / "system_languages.tsv")}
        self.qualifiers = read_tsv(self.data / "qualifier_flags.tsv")
        self.tips = parse_tooltips(tips_dir)
        self.translated, self.missing = {}, []
        if lang != "en":
            path = tips_dir / "translations" / f"{lang}.tsv"
            self.translated = {r["key"]: (r["english"], r["text"]) for r in read_tsv(path)} if path.exists() else {}
        self.titles = self.page_titles()
        self.english = self if lang == "en" else Reference(data_dir, tooltips_dir)

    # ---- texts and names

    def own(self, key, english):
        """A text of the pages in the page's language; remembers the ones that are missing or whose English changed."""
        if self.lang == "en" or not english:
            return english
        known, text = self.translated.get(key, ("", ""))
        if not text or known != english:
            self.missing.append(key)
        return text or english

    def ui(self, key, **values):
        text = self.own(key, UI[key])
        for k, v in values.items():
            text = text.replace("{" + k + "}", str(v))
        return self.localise(text)

    def on_screen(self, key):
        """A name on the screen: a text key, several joined, or plain text."""
        if isinstance(key, list):
            return ": ".join(self.on_screen(k) for k in key)
        row = self.screen.get(key)
        return (row[self.app] or row["eng"]).rstrip(": ") if row else key

    def page_titles(self):
        """English page title -> the translated one, from translations/LANG."""
        if self.lang == "en":
            return {}
        found = {}
        for path in (Path(__file__).resolve().parent.parent / "translations" / self.lang).glob("*.wiki"):
            m = re.match(r"<!--T:Page display title-->\s*\n(.+)", path.read_text(encoding="utf-8"))
            if m:
                found[path.stem.replace("__", ":").replace("--", "/").replace("_", " ")] = m.group(1).strip()
        return found

    def localise(self, text):
        """Links go to the page in the page's language."""
        if self.lang == "en":
            return text

        def link(m):
            target, shown = m.group(1), m.group(2)
            page, _, anchor = target.partition("#")
            if page.endswith("/" + self.lang):
                return m.group(0)
            generated = page.startswith("Field reference/")
            if not page or (page not in self.titles and not generated):
                return m.group(0)
            if shown is None or shown == page:
                shown = self.titles.get(page, shown or page)
            if anchor and not generated:
                anchor = self.heading(page, anchor)
            return f"[[{page}/{self.lang}{'#' + anchor if anchor else ''}|{shown}]]"

        return re.sub(r"\[\[([^\]|]+)(?:\|([^\]]*))?\]\]", link, text)

    def heading(self, page, english):
        """The heading of a guide page in the page's language: the n-th heading of the same translation unit."""
        if page == "Glossary":
            return english  # the ids of the entries are the same in every language
        from check_translation import HEAD_RE, english_units
        from translations import read_translation, title_to_file
        local = read_translation(Path(__file__).resolve().parent.parent / "translations" / self.lang / title_to_file(page))
        for unit, text in (english_units(page) or {}).items():
            names = [h for _, h in HEAD_RE.findall(text)]
            if english in names:
                return HEAD_RE.findall(local[unit])[names.index(english)][1]
        self.missing.append(f"heading {page}#{english}")
        return english

    def link_terms(self, guide, done, texts, english, only=None):
        """Links the terms of a guide page in the texts of a field (or in one other text), each in the first text
        that names it. "done" holds the targets that already have their link under this heading."""
        mine = 2 + list(APP_LANG).index(self.lang)
        texts = list(texts)
        for term in TERMS:
            where, target = term[0], term[1]
            if target in done or guide not in where or (target != only if only else target in RECORD_WORDS):
                continue
            if not any(plain_match(t, NARROWER.get(target, term[2])) for t in english):
                continue
            for i, text in enumerate(texts):
                m = plain_match(text, term[mine])
                if m:
                    link = self.localise(f"[[{target}|{m.group(0)}]]")
                    texts[i] = text[:m.start()] + link + text[m.end():]
                    done.add(target)
                    break
        return texts

    def base_link(self, vocab, shown=None):
        title = self.vocab_title(vocab)
        suffix = "" if self.lang == "en" else "/" + self.lang
        return f"[[Field reference/{BASE}{suffix}#{title}|{shown or title}]]"

    def vocab_title(self, vocab):
        key = "vocab." + vocab
        english = self.config["texts"].get(key) or base_of(vocab).replace("_", " ").capitalize()
        return self.own(key, english)

    def section_title(self, section):
        if "title_is" in section:
            key = "title." + section["title_is"]
            return self.own(key, self.config["texts"][key])
        return self.on_screen(section["title"])

    # ---- fields

    def fields(self, page):
        """(section, field) for every field of a page that has a name on the screen, in the order of the form."""
        spec = self.config["pages"][page]
        for section in spec["sections"]:
            table, own = section["table"], section.get("labels", {})
            cols = self.cols.get(table, {})
            lower = {c.lower(): c for c in cols}
            names = {lower[c.lower()]: r[self.app] or r["eng"] for c, r in self.names.get(table, {}).items() if c.lower() in lower}
            names.update({lower[c.lower()]: self.on_screen(k) for c, k in own.items() if c.lower() in lower})
            listed = [lower[c.lower()] for c in self.names.get(table, {}) if c.lower() in lower]
            first = [lower[c.lower()] for c in own if c.lower() in lower and lower[c.lower()] not in listed]
            order = first + listed
            if section.get("only"):
                order = [lower[c.lower()] for c in section["only"]]
            skip = {x.lower() for x in section.get("skip", [])}
            for name in order:
                if name.lower() in self.automatic or name.lower() in skip:
                    continue
                yield section, self.field(section, table, cols[name], names[name])

    def field(self, section, table, c, label):
        name, ctype = c["COLUMN_NAME"], c["COLUMN_TYPE"]
        _, tooltip, notes = self.tips.get(table, {}).get(name, ("", "", ""))
        key = f"field.{table}.{name}"
        if section.get("variant"):
            alt = self.config["texts"].get(f"field.{section['variant']}.{name}")
            if alt:
                key, tooltip = f"field.{section['variant']}.{name}", alt
        tooltip = tooltip.strip()
        if not tooltip or "`" in tooltip:
            self.missing.append(key + " (no description)")
            tooltip = re.sub(r"`[^`]*`", "", tooltip)
        target = self.fks.get((table, name))
        if not target:
            m = NOTE_FK_RE.search(notes)
            target = m.group(1) if m else None
        target = base_of(target) if target else None

        vocab, vals, links = None, [], self.config["link_kinds"]
        if name.lower().endswith("month"):
            kind = self.ui("kind.month")
        elif name.lower().endswith("day"):
            kind = self.ui("kind.number")
        elif name.lower() == "public":
            kind = self.ui("kind.tick box")
        elif target in links:
            kind = self.ui("kind.link", what=self.own("link." + target, links[target]))
        elif target and target not in self.entity and target in self.vocab:
            kind, vocab = self.ui("kind.list"), target
            entries = [(i, v) for i, v in self.vocab[target] if v]
            subset = self.config.get("value_subsets", {}).get(f"{table}.{name}")
            if subset:
                ids = {r["id"] for r in read_tsv(self.data / subset["file"]) if r[subset["flag"]] == "1"}
            elif target == self.config["language_vocabulary"] and f"{table}.{name}" not in self.config["all_languages_fields"]:
                ids = self.system
            elif target == self.config["qualifier_vocabulary"]:
                flag = "ForDates" if re.search(r"date|born|died|year", name, re.I) else "ForNumbers"
                ids = {r["qualifierID"] for r in self.qualifiers if r[flag] == "1"}
            else:
                ids = None
            ids = section.get("value_ids", {}).get(name, ids)
            vals = [v for i, v in entries if ids is None or i in ids]
        elif ctype.startswith("tinyint(1)"):
            kind = self.ui("kind.tick box")
        elif re.match(r"(tiny|small|medium|big)?int|decimal|float|double", ctype):
            kind = self.ui("kind.number")
        elif re.match(r"(long|medium)?text", ctype):
            kind = self.ui("kind.long text")
        elif re.match(r"date|timestamp|datetime", ctype):
            kind = self.ui("kind.date")
        else:
            kind = self.ui("kind.text")
        fixed = section.get("kinds", {}).get(name)
        if fixed:
            kind = self.ui("kind." + fixed) if "kind." + fixed in UI else self.own("kind." + fixed, fixed)
            vocab, vals = (None, []) if fixed == "number" else (vocab, vals)
        required = ((c["IS_NULLABLE"] == "NO" and c["COLUMN_DEFAULT"] in ("", "NULL") and not ctype.startswith("tinyint(1)")
                     and c["COLUMN_KEY"] != "PRI" and name.lower() not in ("sortorder", "public")
                     and name not in section.get("optional", []))
                    or name in section.get("required", []))
        return {"label": label[:1].upper() + label[1:], "meaning": self.localise(self.own(key, tooltip)), "kind": kind, "required": required,
                "vocab": vocab, "values": vals, "key": key}

    # ---- pages

    def language_line(self, page):
        links = []
        for lang, name in LANG_NAMES.items():
            if lang != self.lang:
                links.append(f"[[Field reference/{page}{'' if lang == 'en' else '/' + lang}|{name}]]")
        return f"<small>{self.ui('ui.languages')} {' · '.join(links)}</small>\n"

    def page_name(self, page):
        """A page of the field reference by its short name in the page's language."""
        name = self.config["pages"][page].get("name")
        if name:
            return self.on_screen(name)
        return page if self.lang == "en" else self.titles.get(page, page)

    def entity_page(self, page):
        out, count, current = [], 0, None
        guide = self.config["pages"][page].get("guide", page)
        english = self.english
        top = self.link_terms(guide, set(), [self.ui("ui.input")], [UI["ui.input"]], only="Glossary#Record")
        out += [self.language_line(page), self.ui("ui.intro", guide=guide), "", *top, "", self.ui("ui.glossary")]
        for (section, f), (_, e) in zip(self.fields(page), english.fields(page), strict=True):
            if section is not current:
                if current is not None:
                    out.append("|}")
                current, done = section, set()
                out.append(f"\n== {self.section_title(section)} ==")
                if section.get("intro"):
                    key = "intro." + section["intro"]
                    text = self.localise(self.own(key, self.config["texts"][key]))
                    out += self.link_terms(guide, done, [text], [self.config["texts"][key]])
                out.append('{| class="wikitable" style="width:100%"')
                out.append(f'! style="width:18%" | {self.ui("ui.field")} !! {self.ui("ui.meaning")} !! style="width:14%" | '
                           f'{self.ui("ui.kind")} !! style="width:28%" | {self.ui("ui.values")}')
            kind = f["kind"] + (f"<br />'''{self.ui('ui.required')}'''" if f["required"] else "")
            values = ""
            if f["vocab"] and f["values"]:
                values = (", ".join(f["values"]) if len(f["values"]) <= INLINE_VALUES
                          else self.ui("ui.entries_see", n=len(f["values"]), link=self.base_link(f["vocab"])))
            meaning, label = self.link_terms(guide, done, [f["meaning"], f["label"]], [e["meaning"], e["label"]])
            out += ["|-", f"| '''{label}''' || {meaning} || {kind} || {values}"]
            count += 1
        out.append("|}")
        out += [f"\n== {self.ui('ui.see_also')} ==", "* " + self.ui("ui.see_guide", guide=guide), "* " + self.ui("ui.see_base"),
                "* " + self.ui("ui.see_reference"), "\n{{Editor guide}}"]
        self.write(page, out)
        print(f"Field reference/{page} [{self.lang}]: {count} fields")

    def base_tables_page(self):
        usage = defaultdict(list)
        for page in self.config["pages"]:
            for section, f in self.fields(page):
                if f["vocab"]:
                    usage[f["vocab"]].append((page, self.section_title(section), f["label"]))
        order = sorted(usage, key=lambda v: self.vocab_title(v).lower())
        out = [self.language_line(BASE), self.ui("ui.base_intro"), "", self.ui("ui.base_intro2"),
               f"\n== {self.ui('ui.edit_heading')} ==", self.ui("ui.edit_1"), "", self.ui("ui.edit_2"), "", self.ui("ui.edit_3"),
               f"\n== {self.ui('ui.overview')} =="]
        for vocab in order:
            title = self.vocab_title(vocab)
            out.append(f"* [[#{title}|{title}]] ({len([1 for _, v in self.vocab[vocab] if v])})")
        suffix = "" if self.lang == "en" else "/" + self.lang
        for vocab in order:
            entries = [v for _, v in self.vocab[vocab] if v]
            out.append(f"\n== {self.vocab_title(vocab)} ==")
            by_page = {}
            for page, sec, _ in usage[vocab]:
                if sec not in by_page.setdefault(page, []):
                    by_page[page].append(sec)
            uses = []
            for page, secs in by_page.items():
                links = ", ".join(f"[[Field reference/{page}{suffix}#{sec}|{sec}]]" for sec in secs)
                uses.append(f"{self.page_name(page)} ({links})")
            out.append(f"'''{self.ui('ui.used_in')}''' " + "; ".join(uses) + ".")
            note = self.config["texts"].get("note." + vocab)
            if note:
                out += ["", self.localise(self.own("note." + vocab, note))]
            out += ["", self.ui("ui.entries", n=len(entries)), '<div style="column-width:15em; column-gap:2em;">']
            out += [f"* {v}" for v in entries]
            out.append("</div>")
        out += [f"\n== {self.ui('ui.see_also')} ==", "* " + self.ui("ui.see_reference"), "* " + self.ui("ui.see_structure"),
                "\n{{Editor guide}}"]
        self.write(BASE, out)
        print(f"Field reference/{BASE} [{self.lang}]: {len(usage)} lists")

    def write(self, page, out):
        draft = "{{Draft}}" if self.lang == "en" else "{{Draft/" + self.lang + "}}"
        guide = "{{Editor guide}}" if self.lang == "en" else "{{Editor guide/" + self.lang + "}}"
        text = draft + "\n" + "\n".join(out).replace("{{Editor guide}}", guide) + "\n"
        name = "Field_reference--" + page.replace(" ", "_") + ("" if self.lang == "en" else "--" + self.lang) + ".wiki"
        Path("pages", name).write_text(text, encoding="utf-8", newline="\n")

    def all_texts(self):
        """Every English text that needs a translation: key -> text."""
        found = dict(UI)
        for page in self.config["pages"]:
            for section, f in self.fields(page):
                if f["meaning"]:
                    found[f["key"]] = f["meaning"]
                for kind in section.get("kinds", {}).values():
                    if "kind." + kind not in UI:
                        found["kind." + kind] = kind
                if section.get("intro"):
                    found["intro." + section["intro"]] = self.config["texts"]["intro." + section["intro"]]
                if "title_is" in section:
                    found["title." + section["title_is"]] = self.config["texts"]["title." + section["title_is"]]
                if f["vocab"]:
                    found["vocab." + f["vocab"]] = self.vocab_title(f["vocab"])
                    note = self.config["texts"].get("note." + f["vocab"])
                    if note:
                        found["note." + f["vocab"]] = note
        for k, v in self.config["link_kinds"].items():
            found["link." + k] = v
        return found


def main(data_dir, tooltips_dir, page, lang="en"):
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    ref = Reference(data_dir, tooltips_dir, lang)
    if page == "texts":
        w = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar=None)
        w.writerow(["key", "english"])
        w.writerows(ref.all_texts().items())
        return
    for p in (list(ref.config["pages"]) + [BASE] if page == "all" else [page]):
        ref.base_tables_page() if p == BASE else ref.entity_page(p)
    if ref.missing:
        print(f"{len(set(ref.missing))} texts missing or outdated: " + ", ".join(sorted(set(ref.missing))[:60]))


if __name__ == "__main__":
    main(*sys.argv[1:5])
