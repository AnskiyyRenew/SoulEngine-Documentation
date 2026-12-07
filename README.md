English | [简体中文](README.zh_CN.md)

# SoulEngine Documentation

Source of the SoulEngine documentation site: one MkDocs project, two languages (English and Simplified Chinese), 11 sections and 76 pages per language, built with Material for MkDocs and published to GitHub Pages.

- **Online:** https://anskiyyrenew.github.io/SoulEngine-Documentation/
- **Offline:** the same sources are exported as `Documentation/` and shipped inside the `love2d-undertale-template` game repository.

## Quick start

Python 3.11 or newer; dependencies are pinned in `requirements.txt`.

```bash
pip install -r requirements.txt

mkdocs serve            # http://127.0.0.1:8000, live reload
mkdocs build            # static site into ./site
mkdocs build --strict   # what CI runs: any warning fails the build
python check_md_lists.py   # also run by CI: fixes silently mis-ordered list items
```

Publishing depends on `mkdocs.yml` alone. A push to the default branch runs `.github/workflows/pages.yml` (install → list check → `mkdocs build --strict` → upload → deploy); a pull request stops after the build.

## Layout

```
.
├─ mkdocs.yml              # theme, markdown extensions, plugins, i18n
├─ requirements.txt        # pinned build dependencies
├─ hooks.py                # drops the redundant "zh CN" wrapper from the nav
├─ docs/
│  ├─ en/                  # English pages — default locale, served at /
│  ├─ zh_CN/               # Simplified Chinese pages — served at /zh_CN/
│  ├─ background/          # light / dark page backgrounds
│  └─ css/custom.css       # theme overrides
├─ check_md_lists.py       # fails the build on silently mis-ordered list items
└─ .github/workflows/pages.yml
```

Both language folders carry the same tree:

```
docs/<lang>/
├─ index.md                # home page
├─ 000_before/             # .pages + index.md + subpages
├─ 010_quick_start/
├─ …                       # 11 sections in total
└─ 100_export/
```

## Adding or editing pages

- **Both languages, or it doesn't ship.** `docs/zh_CN/` is the authored reference; `docs/en/` mirrors it at the same relative path (`docs/zh_CN/020_basic/080_mask.md` ↔ `docs/en/020_basic/080_mask.md`). Write the Chinese page first, then its English counterpart.
- **Section folders** are named `NNN_english_slug`. The numeric prefix only decides sidebar order and is never displayed.
- Every section folder needs two files:
  - `.pages` — the sidebar label, one line, mind the space after the colon:
    ```yaml
    title: Quick Start
    ```
  - `index.md` — the landing page. With `navigation.indexes` the section title links straight to it.
- **Page files** are `NNN_slug.md`. The sidebar title is the first `# H1`; override it with front matter:
  ```markdown
  ---
  title: My Page
  ---
  ```
- Files placed directly under `docs/<lang>/`, outside any section, become top-level entries. Never put an `index.md` in `docs/` itself — it collides with the language folders.
- A missing `.pages` is not fatal, but the raw folder name (`020 basic`) leaks into the sidebar.
- **Nested parameter lists** are fragile: a paragraph indented at the nested-list depth (8 spaces when the item sits at 4) is absorbed into the last `<li>`, and Python-Markdown then prints that item's own sentence *after* its sub-bullets. Keep such trailing paragraphs at the item's own indent and run `check_md_lists.py` before pushing.

## Icons

Icons come from the Material Design set bundled with the theme — nothing to download, nothing to configure.

- **Sidebar:** `icon:` in front matter, most useful on a section `index.md` where it decorates the section title:
  ```markdown
  ---
  title: Battle System
  icon: material/sword-cross
  ---
  ```
- **Body text:** `:material-icon-name:` shortcodes, enabled by `pymdownx.emoji` and `attr_list`:
  ```markdown
  :material-wrench: requires extra software, such as Tiled
  ```
- **Legend the pages use:** `:material-wrench:` needs extra software, `:material-update:` updated since the previous version, `:material-hard-hat:` topic still under construction.

Names can be looked up at [pictogrammers.com/library/mdi](https://pictogrammers.com/library/mdi/); `material/<name>` in front matter is the same icon as `:material-<name>:` in text.

## How the build is wired

- **`mkdocs-static-i18n`, `docs_structure: folder`** builds the site once per locale: `en` at the root, `zh_CN` under `/zh_CN/`. Each language gets its own sidebar and search index.
- **`theme.language: zh`** for the `zh_CN` locale — Material has no `zh_CN` key (`zh`, `zh-Hant`, `zh-TW` only), so the folder keeps the locale name while UI strings come from `zh`.
- **`search.lang: [zh, en]`** so Chinese text is tokenized with jieba.
- **`awesome-pages`** reads the `.pages` files. There is deliberately **no `nav:`** — the sidebar is the folder tree.
- **`hooks.py`** removes the redundant top-level "zh CN" section the i18n plugin leaves behind for underscore locales. It reads the locale list from `mkdocs.yml`, so a new language needs no edit there.
- **`exclude_docs: zh/`** is a safety net for the legacy Chinese tree that once lived in `docs/zh/`; it keeps a stale local copy out of both sidebars.

## Offline build

The copy inside the game template is this project built for `file://`:

```bash
mkdocs build -f mkdocs_offline.yml -d site_offline --clean
```

Two settings differ from `mkdocs.yml`, and both matter:

```yaml
site_url: ""              # relative URLs, so the language switcher works from disk
use_directory_urls: false # links point at real .html files, not at folders
```

With those, `site_offline/index.html` and `site_offline/zh_CN/index.html` open by double-click — links, images and search results included — and the folder can be copied straight into the game repository as `Documentation/`. `mkdocs_offline.yml` is a local helper and is not tracked; recreate it by copying `mkdocs.yml` and applying the two lines above.

## Notes

- `site/` and `site_offline/` are build output and are ignored by git.
- `docs/js/code-copy.js` predates the theme's `content.code.copy` feature and is no longer loaded by any page.
- The online site and the offline copy are two separate exports of the same sources: publish with `mkdocs.yml`, ship with `mkdocs_offline.yml`.
