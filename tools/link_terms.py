"""Links specialist terms to the place that explains them, in five languages.

    python tools/link_terms.py                 report: terms without a link, with their context
    python tools/link_terms.py --write         add the links to pages/ and translations/
    python tools/link_terms.py [--write] "Page title"...

Many readers do not know words such as "template", "alias" or "bon à tirer". On every guide page the first
mention of such a term is a link: to the section that explains how to use it, or to the Glossary. TERMS
below says which words, where they lead, and how they are written in each language.

A link is added in the first paragraph (translation unit) in which English and all four translations name
the term; "no common unit" lists terms for which there is none, to be linked by hand. A term that already
has its link on the page is left alone, so the tool can be run again after every change. Read the report
before --write: a word can mean something else ("edition" of a book).

The generated pages of the field reference get their links from the same table, in gen_field_reference.py.

Not touched: headings, existing links, and names of buttons or fields that only contain the word.
After --write: publish, mark, pull and push as usual (see README).
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from check_translation import HEAD_RE, LINK_RE, english_units  # noqa: E402
from translations import LANGS, read_translation, title_to_file  # noqa: E402

B = "Building a catalogue raisonné"
HOW = "How openCR is structured"
REC = "How openCR is structured/Records and their sections"
VISITOR = ["Main Page", "Visiting openCR", "Browsing a catalogue", "Reading an artwork page", "Search by photo",
           "Biography, bibliography and exhibitions", "Your account", "FAQ", "Features"]
EDITOR = [B, HOW, REC, "Artists", "Objects", "Publications", "Events", "Directory", "Dealers and offers",
          "Relations", "Sources and citations"]
ALL = VISITOR + EDITOR


def but(pages, *without):
    return [p for p in pages if p not in without]


# pages, target, then the words in en, es, de, fr, it (regular expressions, whole words)
TERMS = [
    (EDITOR + ["Features"], "Artists#Templates",
     r"[Tt]emplates?", r"[Pp]lantillas?", r"Vorlagen?", r"[Mm]odèles?", r"[Mm]odell[oi]"),
    (EDITOR, "Artists#Tags", r"[Tt]ags?", r"[Mm]arcador(?:es)?(?: de contenido)?", r"Tags?(?: \(Inhaltsmarkierung(?:en)?\))?", r"[Mm]ots?-clés?", r"[Tt]ag"),
    (VISITOR, "Glossary#Tag", r"[Tt]ags?", r"[Mm]arcador(?:es)?(?: de contenido)?", r"Tags?(?: \(Inhaltsmarkierung(?:en)?\))?", r"[Mm]ots?-clés?", r"[Tt]ag"),
    ([B], "Artists#Biographies", r"[Bb]iograph(?:y|ies)", r"[Bb]iografías?", r"Biographien?", r"[Bb]iographies?", r"[Bb]iografi[ae]"),
    ([B], "Artists#Selected languages",
     r"selected languages", r"idiomas seleccionados", r"ausgewählte Sprachen", r"langues choisies", r"lingue scelte"),
    (EDITOR, "Artists#Definition of categories",
     r"[Cc]ategor(?:y|ies)", r"[Cc]ategorías?", r"Kategorien?", r"[Cc]atégories?", r"[Cc]ategori[ae]"),
    (VISITOR, "Glossary#Category",
     r"[Cc]ategor(?:y|ies)", r"[Cc]ategorías?", r"Kategorien?", r"[Cc]atégories?", r"[Cc]ategori[ae]"),
    (EDITOR, "Glossary#Alias", r"[Aa]lias", r"[Aa]lias", r"Alias", r"[Aa]lias", r"[Aa]lias"),
    (ALL, "Glossary#EditMode",
     r"Edit Mode", r"Modo de edición", r"Bearbeitungsmodus", r"Mode édition", r"Modalità di modifica"),
    (ALL, "Glossary#PROMenu", r"PRO menu", r"Menú PRO", r"PRO-Menü", r"Menu PRO", r"Menu PRO"),
    (ALL, "Glossary#Vocabulary",
     r"[Vv]ocabular(?:y|ies)", r"[Vv]ocabularios?", r"Vokabular(?:e|ien|s)?", r"[Vv]ocabulaires?", r"[Vv]ocabolari[o]?"),
    (ALL, "Glossary#Qualifier",
     r"[Qq]ualifiers?", r"[Cc]alificador(?:es)?", r"Zus[aä]tz(?:e|en)?",
     r"[Pp]récisions?", r"[Pp]recisazion[ei]"),
    (ALL, "Glossary#Suite", r"[Ss]uites?", r"[Ss]uites?", r"Suiten?", r"[Ss]uites?", r"[Ss]uite"),
    (but(ALL, "Publications", "Sources and citations"), "Glossary#Edition",
     r"[Ee]ditions?", r"[Ee]dici(?:ón|ones)", r"Auflagen?", r"[ÉEé]ditions?", r"[Ee]dizion[ei]"),
    (ALL, "Glossary#ArtistsProof",
     r"[Aa]rtist's proofs?", r"[Pp]ruebas? de artista", r"Künstlerexemplar(?:e|en)?", r"[Éé]preuves? d’artiste", r"[Pp]rov[ae] d’artista"),
    (ALL, "Glossary#TrialProof",
     r"[Tt]rial proofs?", r"[Pp]ruebas? de estado", r"Zustandsdrucken?", r"[Éé]preuves? d’essai", r"[Pp]rov[ae] di stato"),
    (ALL, "Glossary#BonATirer", r"[Bb]on à tirer", r"[Bb]on à tirer", r"[Bb]on à tirer", r"[Bb]on à tirer", r"[Bb]on à tirer"),
    (["Objects"], "Glossary#HorsCommerce", *[r"[Hh]ors commerce"] * 5),
    (["Objects"], "Glossary#PrintersProof",
     r"[Pp]rinter's proofs?", r"[Pp]ruebas? de impresor", r"Druckerexemplare?", r"[Éé]preuves? d’imprimeur", r"[Pp]rov[ae] dello stampatore"),
    (["Objects"], "Glossary#PosthumousEdition",
     r"[Pp]osthumous editions?", r"[Ee]dici(?:ón|ones) póstumas?", r"[Pp]osthumen? Auflagen?", r"[ÉEé]ditions? posthumes?",
     r"[Ee]dizion[ei] postum[ae]"),
    (["Objects"], "Glossary#SightSize", r"sight size", r"a la vista|medida vista", r"Lichtmaß", r"à vue", r"a vista"),
    (["Objects", "Relations"], "Glossary#Impression",
     r"impressions", r"ejemplares(?= de una estampa)|(?<=número de )ejemplares|estampas(?= o ejemplares)", r"Abzüge",
     r"épreuves(?= d’une estampe| et sa num| ou d’exemplaires)|(?<=du nombre d’)épreuves",
     r"esemplari(?= di una stampa)|(?<=numero di )esemplari|(?<=numero totale di )esemplari"),
    (ALL, "Glossary#Cast", r"[Cc]asts?", r"[Ff]undici(?:ón|ones)", r"G[uü]sse?n?", r"[Ff]ontes?", r"[Ff]usion[ei]"),
    (ALL, "Glossary#Multiple", r"[Mm]ultiples", r"[Mm]últiples", r"Multiples", r"[Mm]ultiples", r"[Mm]ultipli"),
    (EDITOR, "Objects#Provenance",
     r"[Oo]wnership histor(?:y|ies)|[Pp]rovenance", r"[Hh]istorial(?:es)? de propiedad|[Pp]roveniencia|[Pp]rocedencia",
     r"Provenienz(?:en)?", r"[Pp]rovenances?", r"[Ss]tori[ae] della proprietà|[Pp]rovenienza"),
    (VISITOR, "Glossary#Provenance",
     r"[Oo]wnership histor(?:y|ies)|[Pp]rovenance", r"[Hh]istorial(?:es)? de propiedad|[Pp]roveniencia|[Pp]rocedencia",
     r"Provenienz(?:en)?", r"[Pp]rovenances?", r"[Ss]tori[ae] della proprietà|[Pp]rovenienza"),
    (EDITOR, "Objects#Attribution",
     r"[Aa]ttributions?", r"[Aa]tribuci(?:ón|ones)", r"Zuschreibung(?:en)?", r"[Aa]ttributions?", r"[Aa]ttribuzion[ei]"),
    (VISITOR, "Glossary#Attribution",
     r"[Aa]ttributions?", r"[Aa]tribuci(?:ón|ones)", r"Zuschreibung(?:en)?", r"[Aa]ttributions?", r"[Aa]ttribuzion[ei]"),
    (ALL, "Glossary#Monogram",
     r"[Mm]onogram(?:s|med)?", r"[Mm]onogram(?:as?|ad[oa]s?)", r"[Mm]onogramm(?:e|iert)?", r"[Mm]onogramm(?:es?|ée?s?)",
     r"[Mm]onogramm(?:a|i|at[oaie])"),
    (ALL, "Glossary#Watermark",
     r"[Ww]atermark(?:s|ed)?", r"[Ff]iligranas?|[Mm]arcas? de agua", r"Wasserzeichen", r"[Ff]iligranes?", r"[Ff]iligran[ae]"),
    ([B, HOW, REC, "Objects", "Relations", "Reading an artwork page"], "Glossary#Agent",
     r"[Aa]gents?", r"[Pp]artícipes?", r"Beteiligte[nr]?", r"[Ii]ntervenants?", r"[Pp]ersone (?:ed|e gli) enti|[Pp]ersona o (?:un )?ente"),
    (ALL, "Glossary#Component", r"[Cc]omponents?", r"[Cc]omponentes?", r"Komponenten?", r"[Cc]omposants?", r"[Cc]omponent[ei]"),
    (EDITOR, "Objects#Images",
     r"main image", r"imagen principal", r"Hauptbild(?:er)?", r"image principale", r"immagine principale"),
    (ALL, "Glossary#CollectingSociety",
     r"[Cc]ollecting societ(?:y|ies)", r"(?:[Ss]ociedad|[Ee]ntidad)(?:es)? de gestión(?: de derechos)?(?: de autor)?",
     r"Verwertungsgesellschaft(?:en)?", r"[Ss]ociétés? de gestion(?: collective)?(?: (?:des|de) droits(?: d’auteur)?)?|[Ss]ociétés? d’auteurs",
     r"[Ss]ocietà di gestione(?: collettiva)?(?: dei diritti)?(?: d’autore)?"),
    (ALL, "Glossary#PlatformAdministrator",
     r"platform administrator", r"administrador de la plataforma", r"Plattform-Administrator", r"administrateur de la plateforme",
     r"amministratore della piattaforma"),
    ([HOW, REC, "Objects", "Events", "Directory"], B + "#From draft to publication",
     r"drafts?", r"borrador(?:es)?", r"Entw[uü]rfe?n?", r"brouillons?", r"bozz[ae]"),
    (EDITOR + ["Features"], B + "#Revision requests",
     r"[Rr]evision requests?", r"[Ss]olicitud(?:es)? de revisión", r"Prüfanfragen?", r"[Dd]emandes? de vérification", r"[Rr]ichiest[ae] di verifica"),
    (EDITOR, "Objects#Before publishing",
     r"Data maintenance", r"Mantenimiento de datos", r"Datenpflege", r"Maintenance des données", r"Manutenzione dei dati"),
    (EDITOR, "Objects#Creating an object",
     r"Mass New Objects Upload|Easy object creation", r"Carga masiva de nuevos objetos|Creación rápida de objeto",
     r"Massen-Upload neuer Objekte|Objekterstellung", r"Téléversement en masse de nouvelles œuvres|Création simple d’une œuvre",
     r"Caricamento in massa di nuove opere|Creazione semplice di un’opera"),
    (EDITOR, "Directory#The main record",
     r"Easy directory creation", r"Creación rápida de[^']*directorio[^']*", r"Adressbuch-Erstellung", r"Création simple[^']*carnet[^']*",
     r"Creazione semplice[^']*rubrica[^']*"),
    ([HOW, REC, "Relations"], "Objects#Classification",
     r"[Cc]orrection data|[Cc]orrections? and supplement(?:s|ary records)", r"[Dd]atos de corrección|[Cc]orrecciones y (?:suplementos|complementos)",
     r"Korrekturdaten|Korrekturen und Ergänzungen", r"[Dd]onnées de correction|[Cc]orrections et compléments",
     r"[Dd]ati di correzione|[Cc]orrezioni e integrazioni"),
    (EDITOR, "Glossary#EditorsSite",
     r"editors' site", r"sitio de los editores", r"Website der Bearbeiter", r"site des rédacteurs", r"sito dei curatori"),
    (but(ALL, "Publications"), "Glossary#PrintRun",
     r"[Pp]rint run|tirage", r"[Tt]irada", r"Auflagenhöhe|Druckauflage", r"[Tt]irage", r"[Tt]iratura"),
    (ALL, "Glossary#MultiPartWork", r"triptychs?", r"trípticos?", r"Triptych(?:on|ons|en)?", r"triptyques?", r"trittic[oi]"),
    (ALL, "Glossary#LotNumber", r"lot number", r"número de lote|(?<=catálogo o de )lote", r"Losnummer",
     r"numéro de lot|(?<=catalogue ou de )lot", r"numero di lotto|(?<=catalogo o di )lotto"),
    (but(EDITOR, HOW, REC) + ["Search by photo"], "Glossary#MainData",
     r"[Mm]ain data", r"[Dd]atos principales", r"Hauptdaten", r"[Dd]onnées principales", r"[Dd]ati principali"),
    (but(EDITOR, HOW) + ["Features"], "Glossary#Record",
     r"records?", r"registros?", r"Datens[aä]tz(?:e|en|es)?", r"fiches?", r"sched[ae]"),
    ([B, "Relations"], "Glossary#Section", r"[Ss]ections?", r"[Ss]ecci(?:ón|ones)", r"Abschnitte?n?s?", r"[Ss]ections?", r"[Ss]ezion[ei]"),
    (ALL, "Glossary#UTC", r"UTC", r"UTC", r"UTC", r"UTC", r"UTC"),
    (ALL, "Glossary#AAT", *[r"Art & Architecture Thesaurus(?: \(AAT\))?"] * 5),
    (["Main Page", "Features", "FAQ", "Visiting openCR", "Reading an artwork page", B, HOW], "Glossary#CatalogueRaisonne",
     r"[Cc]atalogues? raisonnés?", r"[Cc]atálogos? razonados?", r"Werkverzeichnis(?:se|ses|sen)?", r"[Cc]atalogues? raisonnés?",
     r"[Cc]atalog(?:o|hi) ragionat[oi]"),
    (ALL, B + "#Who can do what",
     r"[Aa]rtist administrators?", r"[Aa]dministrador(?:es)? de artista", r"Künstler-Admins?", r"[Aa]dministrateurs? d(?:e l)?’artistes?",
     r"[Aa]mministrator[ei] dell’artista"),
    (ALL, "Sources and citations#Reading sources",
     r"Accessible view", r"Vista accesible", r"Barrierefreie Ansicht", r"Affichage accessible", r"Vista accessibile"),
]
BLOCKED = re.compile(r"\[\[.*?\]\]|\[https?:[^\]]*\]|https?://\S+|<[^>]+>|\{\{.*?\}\}|^=+.*=+[ \t]*$|^!.*$|^\{\|.*$", re.M)
SPAN = re.compile(r"('{2,5})(?!')(.+?)(?<!')\1(?!')")
FIRST_CELL = re.compile(r"^\|(?![-}])([^|\n]+)\|\|", re.M)  # the first cell of a table row names something


def plain_match(text, words):
    """The first place where the term stands in running text, or is the whole of a name (bold, italics, first cell)."""
    blocked = [m.span() for m in BLOCKED.finditer(text)]
    names = [(m.start(2), m.end(2)) for m in SPAN.finditer(text)]
    names += [(m.start(1), m.end(1)) for m in FIRST_CELL.finditer(text)]
    for m in re.finditer(rf"(?<![\w-])(?:{words})(?![\w-])", text):
        if any(a < m.end() and m.start() < b for a, b in blocked):
            continue
        inside = [(a, b) for a, b in names if a <= m.start() and m.end() <= b]
        if any(text[a:b].strip(" :.;,'") != m.group(0) for a, b in inside):
            continue
        return m
    return None


def headings(units):
    return {u: [h for _, h in HEAD_RE.findall(t)] for u, t in units.items()}


class Pages:
    def __init__(self):
        self.en, self.local = {}, {}
        for title in ALL + ["Glossary"]:
            self.en[title] = english_units(title)
            for lang in LANGS:
                self.local[title, lang] = read_translation(ROOT / "translations" / lang / title_to_file(title))

    def anchor(self, target, lang):
        """The target in the other language: the heading of the translated page, or the same id."""
        page, _, anchor = target.partition("#")
        if page == "Glossary" or not anchor:
            return anchor
        for unit, heads in headings(self.en[page]).items():
            if anchor in heads:
                found = headings(self.local[page, lang])[unit][heads.index(anchor)]
                return re.sub(r"'{2,}|<[^>]+>", "", found).strip()
        raise SystemExit(f"no heading {target}")

    def link(self, target, title, lang, shown):
        page, _, _ = target.partition("#")
        anchor = target.partition("#")[2] if lang == "en" else self.anchor(target, lang)
        if page == title:
            where = ""
        else:
            where = page if lang == "en" else f"{page}/{lang}"
        return f"[[{where}{'#' + anchor if anchor else ''}|{shown}]]"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    write = "--write" in sys.argv
    wanted = [a for a in sys.argv[1:] if not a.startswith("--")] or ALL
    pages = Pages()
    texts = {lang: {} for lang in ["en"] + LANGS}
    added = alone = 0
    for term in TERMS:
        where, target, words = term[0], term[1], dict(zip(["en"] + LANGS, term[2:]))
        target_page, _, target_anchor = target.partition("#")
        for title in [p for p in ALL if p in where and p in wanted]:
            units = {"en": pages.en[title], **{l: pages.local[title, l] for l in LANGS}}
            links = [t.split("|")[0] for t, _ in LINK_RE.findall("\n".join(units["en"].values()))]
            if target in links or (target_page == title and "#" + target_anchor in links):
                continue
            first = None
            for unit in units["en"]:
                if target_page == title and target_anchor in headings(units["en"])[unit]:
                    break  # the explanation itself: from here on the reader has it
                found = {l: plain_match(units[l].get(unit, ""), words[l]) for l in units}
                if found["en"] and first is None:
                    first = unit, [l for l in LANGS if not found[l]], found["en"]
                if all(found.values()):
                    added += 1
                    print(f"\n{title} T:{unit} -> {target}")
                    for l, m in found.items():
                        text = units[l][unit]
                        print(f"  {l}: …{text[max(0, m.start() - 45):m.start()]}[{m.group(0)}]{text[m.end():m.end() + 30]}…".replace("\n", " "))
                        units[l][unit] = text[:m.start()] + pages.link(target, title, l, m.group(0)) + text[m.end():]
                        texts[l].setdefault((title, unit), text)
                    break
            else:
                unit = None
            if first and not (unit and all(found.values())):
                alone += 1
                unit, missing, m = first
                text = units["en"][unit]
                print(f"\n{title} T:{unit} -> {target}: no common unit (first: no match in {', '.join(missing)}): "
                      f"…{text[max(0, m.start() - 40):m.end() + 30]}…".replace("\n", " "))
    if write:
        for lang, changed in texts.items():
            for (title, unit), old in changed.items():
                path = ROOT / ("pages" if lang == "en" else f"translations/{lang}") / title_to_file(title)
                raw = path.read_text(encoding="utf-8")
                new = (pages.en[title] if lang == "en" else pages.local[title, lang])[unit]
                if raw.count(old) != 1:
                    raise SystemExit(f"{path.name} T:{unit}: the text of the unit stands {raw.count(old)} times")
                path.write_bytes(raw.replace(old, new).encode("utf-8"))
    print(f"\n{added} links{'' if write else ' to add'}, {alone} terms without a common unit")


if __name__ == "__main__":
    main()
