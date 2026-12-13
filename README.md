# openCR Wiki sources

Source of the pages on https://opencr.com/wiki/ (MediaWiki). The English
pages here are the reference version; the wiki is published from them.

The texts of this wiki are written and translated by Claude, an AI model made by
Anthropic, for the openCR team. The wiki says so on its About page, in the footer
of every page and in the `{{Draft}}` box.

## Layout

- `pages/` — one file per wiki page, in wikitext. The file name is the page
  title with `:` written as `__`, `/` (subpages) as `--` and spaces as `_`
  (`Template__Draft.wiki` → `Template:Draft`,
  `How_openCR_is_structured--Records_and_their_sections.wiki` →
  `How openCR is structured/Records and their sections`).
- `tools/publish.sh` — publishes page files through the bot account.

## Publishing

```bash
tools/publish.sh pages/*.wiki
```

The script reads the bot credentials from
`~/.config/opencr-wiki/bot.env` (`WIKI_API`, `WIKI_BOT_USER`,
`WIKI_BOT_PASS`). That file is not part of the repository.

`MediaWiki:` pages (sidebar, interface messages) need interface rights the
bot does not have. The script skips them; they are published on the server
with MediaWiki's `edit` maintenance script:

```bash
ssh opencr-wiki -p 222 'cd ~/public_html/opencr_com/w && php85 maintenance/run.php edit --user "OpenCR Claude" --bot --summary "Update sidebar" "MediaWiki:Sidebar"' < pages/MediaWiki__Sidebar.wiki
```

The side menu links to `Special:MyLanguage/…`, so it leads to the pages in the
reader's interface language. Its labels are messages of their own, such as
`MediaWiki:Glossary/fr`; `translations/sidebar.tsv` has them all. They are saved
in the same way as the menu, one `edit` per message.

The footer line that names Claude as the author is the message
`MediaWiki:Copyright-footer`, with `/es`, `/de`, `/fr` and `/it`
(`pages/MediaWiki__Copyright-footer*.wiki`), saved in the same way. Readers
with any other interface language get the English line of
`MediaWiki:Opencr-ai-notice`, added by a `SkinAddFooterLinks` hook at the end of
`LocalSettings.php` on the server. The hook looks for the word "Claude" in
`Copyright-footer`, so keep the name in those five messages.

## Translations

The guides are translated into Spanish, German, French and Italian with the
Translate extension. A translatable English page carries `<languages/>` at the top and
its text inside `<translate>` tags. Marking it for translation splits the text
into units and numbers them with `<!--T:n-->` markers. The translations appear
as `Page/es`, `Page/de`, `Page/fr` and `Page/it`. `{{Draft}}` and the navigation templates are
translatable as well, and a translated page shows them in its own language.

- `translations/es/`, `de/`, `fr/`, `it/` — one file per page, named like the
  English file. Each unit starts with a marker line `<!--T:n-->`;
  `<!--T:Page display title-->` holds the translated title. Links point to
  the translated page (`[[Glossary/es|Glosario]]`).
- `tools/translations.py` — marks pages, pulls the marked source back, pushes
  translations and lists missing or outdated units.

```bash
python tools/translations.py mark "Glossary"        # templates: add --transclusion --no-title
python tools/translations.py pull "Glossary"        # the markers belong in pages/ too
python tools/translations.py push es translations/es/Glossary.wiki
python tools/translations.py status
```

When an English page changes: publish it with its markers, mark it again
(changed units become outdated), pull it, update the translations, and push
them. Push with `--clear-fuzzy` to keep an outdated translation that needs no
change. Only these four languages are open for translation.

The navigation templates put translated pages into language categories
(`[[Category:Visitor guide{{#translation:}}]]` gives `Category:Visitor guide/es`).
Those category pages are ordinary pages in `pages/`
(`Category__Visitor_guide--es.wiki`); after publishing a new one, set its page
language with `python tools/translations.py setlang es "Category:Visitor guide/es"`.
The wiki allows about 90 edits a minute; `push` waits when it hits the limit.

After a large push some translated pages can lag behind their units, although
`status` says complete. The wiki's own script rebuilds them all in 15 seconds:

```bash
ssh opencr-wiki -p 222 'cd ~/public_html/opencr_com/w && php85 maintenance/run.php ./extensions/Translate/scripts/refresh-translatable-pages.php'
```

## Field reference

The pages `Field reference/…` are generated, not written by hand. Their
sources are deliberately **not** in this public repository, because they
name database tables and columns:

- the field descriptions, the page configuration and their translations live
  in the private application repository (`docs/tooltips/*.md`,
  `wiki-reference.json` and `translations/<lang>.tsv` in open.cr_reports);
- the names of the fields and the headings come from the interface texts of
  the application, so the pages name them as the pop-ups do, in five languages;
- the live schema and the vocabularies are read from the database with
  read-only queries.

Working files go to `data/`, which is ignored by Git. The steps (`APP` = a
checkout of open.cr_reports, `TOOLTIPS` = its `docs/tooltips`):

```bash
php tools/extract_field_labels.php APP > data/field_labels.tsv
php tools/extract_field_labels.php APP texts > data/interface_texts.tsv
python tools/vocab_sql.py data/columns.tsv data/fks.tsv TOOLTIPS/wiki-reference.json eng > data/vocab.sql   # also deu, spa, fra, ita
python tools/gen_field_reference.py data TOOLTIPS all        # English
python tools/gen_field_reference.py data TOOLTIPS all fr     # French: pages "Field reference/Objects/fr" …
python tools/gen_field_reference.py data TOOLTIPS texts      # every English text that needs a translation
```

`columns.tsv`, `fks.tsv`, `vocab_<lang>.tsv` and the small filter files
`qualifier_flags.tsv`, `system_languages.tsv` and `event_relation_flags.tsv`
come from read-only queries on the database. The filters reproduce what the
forms offer: date fields only date qualifiers, language fields only the system
languages, event roles per kind of participant. The generator names fields
without a description, and texts whose translation is missing or whose English
has changed since.

The pages of the other languages are ordinary pages: after publishing new
ones, set their language with `python tools/translations.py setlang fr TITLE…`.
Only the overview page `Field reference` uses the Translate extension.

Specialist words in the tables link to their explanation: the generator takes the terms
from `tools/link_terms.py` and links the first mention under each heading. After a change
to that table, generate the pages again.

`tools/check_translation.py LANG` checks the translations of the guides
without the wiki: missing units, markup, links and headings.
`tools/check_labels.py LANG` checks that they quote the names openCR itself shows
in that language.

## Conventions

- Field and section names are written as they appear in the forms, never as
  database column names.
- Readers want different amounts of detail: some only show their works, some prepare a
  printed catalogue, some document every fact with its source. Every text says what is
  enough for a simple catalogue and what is extra; optional detail is never presented as
  a duty (see "How much detail do you want?" in `Building a catalogue raisonné`).
- The sections "What is enough, what is extra" keep two questions apart: what a record
  holds, and which records to create. Each has a minimum and a maximum, in a table with one
  column per question. Never mix them: "city and country" is data of a record, "all earlier
  owners" is a choice of records.
- Many readers do not know words such as "template", "alias" or "bon à tirer". The first
  mention of such a term on a page links to the section that explains it, or to the
  Glossary. `python tools/link_terms.py` lists the terms that still lack their link, and
  `--write` adds the links in all five languages; its table `TERMS` holds the terms. A
  new term gets a Glossary entry with `<span id="…"></span>` (the same id in every
  language) and a line in that table.
- Facts are checked against the code, the forms and the field notes in
  `docs/` of the openCR application repository (open.cr_reports); nothing is guessed.
- `{{Draft}}` says that Claude wrote the page and that no person has reviewed it
  in full. Remove it only when a person has reviewed the whole page.
- New pages start with `{{Draft}}` and end with `{{Editor guide}}` (editor
  guide pages).
