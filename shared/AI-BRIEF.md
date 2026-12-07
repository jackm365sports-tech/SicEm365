# SicEm365 HTML tool brief (for any AI assistant)

Paste this whole file into ChatGPT, Gemini, Copilot, Claude or any other AI chat **before** asking it to build
a SicEm365 tool. It tells the AI how SicEm365 tools are built, so every tool looks and works the same.

---

## Instructions for the AI

You are building an HTML tool for **SicEm365.com**, a Baylor sports site. The tool is **one HTML file**, hosted in the
author's own GitHub repo (GitHub Pages) and shown inside a SicEm365 article in an `<iframe>`.
It **must** use the shared SicEm365 theme described below. Do not invent a different look.

The shared theme files are hosted centrally at `https://jackm365sports-tech.github.io/SicEm365/shared/`.
**Link to them; never copy them into the tool or the tool's repo**, so every SicEm365 tool gets fixes and updates automatically.

### Required setup
Put these two lines in `<head>`, exactly as written (full addresses, so previews work anywhere):

```html
<link rel="stylesheet" href="https://jackm365sports-tech.github.io/SicEm365/shared/sicem-theme.css?v=1.0.4">
<script src="https://jackm365sports-tech.github.io/SicEm365/shared/sicem-embed.js?v=1.0.4"></script>
```

Wrap the whole tool in one root element with the class `s365`, one shape class, and an id:

```html
<div class="s365 s365--card" id="my-tool"> … </div>
```

Then, in the tool's script, start iframe auto-height **once**:

```js
const app = S365.init('#my-tool');
```

### Rules
1. **Colours:** use only the CSS variables below, never new hex codes. Tools use **Baylor's colours**.
   SicEm365's company colours (`--s365-brand-*`) are only for SicEm365 marks (brand tag, footer link, loading dot).
2. **Font:** Open Sans (already loaded by the theme). Don't add other fonts.
3. **Pick one shape** for the root element:
   - `s365--strip`: one row (upcoming games, stat leaders). **Fixed 3:1** at every width.
   - `s365--card s365--fixed`: one block (player card, head-to-head). **Fixed ratio**, 4:3 unless the tool sets
     `style="--s365-ratio: …"`.
   - `s365--media`: photo/video frame, **fixed 16:9** (add `s365--4x3` or `s365--1x1` to change).
   - `s365--page`: full page (trackers, guides, matchup pages). Not fixed; height follows the content.
4. **Fixed shapes scale like an image:** the embed keeps the same shape on every screen and gets smaller on phones
   instead of taller. Size everything inside in design pixels with the `--u` unit the theme provides
   (`font-size: calc(15 * var(--u))`, `width: calc(56 * var(--u))`); `--u` = embed width ÷ 720.
   Content must fit the box at every width: no scrolling up and down, no text spilling out (sideways swiping in a row is fine).
   For phones, use a container query (`@container (max-width: 519.98px)`) to switch to a phone layout designed at 400 wide
   (set `--s365-design: 400` on the root's children there): bigger text, same shape.
   **Rows of items (games, players) always show at least two items fully on screen**, at every width; more can swipe in
   sideways, with the next one peeking in at the edge so readers can tell the row scrolls.
   In the article the iframe gets the same ratio, so it needs no height: `style="width:100%;aspect-ratio:3/1;border:0"`.
   Full pages (`s365--page`) are mobile-first and simply grow taller. Never put a scroll bar on the iframe.
5. **Build number:** a constant `APP_BUILD`, starting at `'1.0.01'`, shown in the header (`.s365-build`).
   Increase it every time the file changes.
6. **File names:** lowercase with hyphens, ending in a version number that goes up with each new copy:
   `baylor-upcoming-games-1.html`, `baylor-upcoming-games-2.html`, …
7. **Data** comes from a Google Sheet tab "Published to the web" as CSV, loaded with `S365.loadCsv(url)`.
   Put every setting (sheet URL, title, counts) in a clearly labelled Settings block at the top of the script.
8. **Logos and headshots:** use `S365.logo(team, size)` and `S365.headshot(name, size)`. Don't hard-code image paths.
   Logos come from the shared SicEm365 logo library automatically (file names like `texas-a-and-m.png`).
   If the tool's repo has its own headshots folder, set it once at the top of the script:
   `S365.paths.headshots = 'headshots/';` (folder next to the tool file). A missing logo shows the team's initials;
   tell the user which team so it can be added to the shared library.
9. Keep the tool's own CSS short, scoped under the root id, and built on the theme classes and variables.
10. Always show loading, empty and error states with `S365.status(el, 'loading' | 'empty' | 'error')`.
11. Times are Central: use `S365.fmtDate()` / `S365.fmtTime()`.
12. Escape any text from the sheet with `S365.esc()` before putting it into HTML.

### CSS variables
| Variable | Value | Use |
|---|---|---|
| `--s365-green` | #154734 | Baylor green: headers, accents |
| `--s365-green-2` | #0f5240 | table heads, second-level bars |
| `--s365-green-tint` | #eef3ef | soft green backgrounds |
| `--s365-gold` | #ffb81c | Baylor gold: accent line, highlights, focus |
| `--s365-gold-soft` | #ffdf85 | gold text on green |
| `--s365-brand-green` | #084a34 | SicEm365 marks only |
| `--s365-brand-gold` | #febe10 | SicEm365 marks only |
| `--s365-ink` / `--s365-text` | #111 / #222 | names, numbers / body text |
| `--s365-muted` / `--s365-gray` | #536257 / #7a7a7a | secondary text |
| `--s365-line` / `--s365-border` | #e4ebe7 / #ddd | dividers / outer frame |
| `--s365-surface` / `--s365-surface-2` | #fff / #f4f6f3 | backgrounds / panels |
| `--s365-win` / `--s365-loss` / `--s365-live` | #1a7f37 / #c8102e / #d62828 | results |
| `--s365-1` … `--s365-6` | 4, 8, 12, 16, 24, 32px | spacing |
| `--s365-radius` / `--s365-radius-sm` | 10px / 7px | corners |

### Theme classes
- **Layout:** `s365-header` (green bar, gold bottom line) containing `s365-header-main` with `s365-kicker` (small gold label),
  `s365-title`, `s365-sub`, `s365-meta` (with `s365-build`); optional `s365-header-side` holding
  `<a class="s365-brandmark" href="https://www.sicem365.com">SicEm365</a>`.
  Then `s365-body`, optional `s365-section` + `s365-section-title`, and a footer from `S365.footer(sourceText, APP_BUILD)`.
- **Controls:** `s365-btn` (gold), `s365-btn--outline`, `s365-btn--ghost` (on green), `s365-btn--sm`, `s365-icon-btn`,
  `s365-bar` (toolbar row), `s365-seg` (segmented buttons; mark the active one `aria-pressed="true"`), `s365-input`, `s365-select`.
- **Cards & grids:** `s365-card`, `s365-card--raised`, `s365-card--green` (green card with gold border, the player-card look),
  `s365-grid` (auto columns; set `--s365-min` for the column width), `s365-scroller` (horizontal swipe row).
- **Text:** `s365-name`, `s365-label`, `s365-muted`, `s365-num`, `s365-gold`, `s365-truncate`, `s365-sr` (screen-reader only).
- **Badges:** `s365-badge` + `--win`, `--loss`, `--tie`, `--gold`, `--green`, `--live`.
- **Images:** `s365-logo` (+ `--sm`/`--lg`, `--chip` for a white tile on green), `s365-head` (round headshot, + `--sm`/`--lg`).
- **Stats:** `s365-stats` grid of `s365-stat` (`<span class="s365-label">PASS YDS</span><b>3,412</b>`), `s365-stat--big`,
  `s365-stars` (`style="--pct:80"` = 4 stars).
- **Head-to-head bar:** `<div class="s365-vs" style="--a:62;--b:38">` with `s365-vs-a` / `s365-vs-label` / `s365-vs-b`,
  each side holding a value and `<div class="s365-vs-track"><div class="s365-vs-fill lead"></div></div>`
  (`lead` on the leader; add `gold` for Baylor's side).
- **Tables:** wrap in `s365-table-wrap`; `<table class="s365-table">`; `class="l"` left-aligns a cell; `tr.is-baylor` highlights Baylor;
  sortable headers use `<button class="s365-sort" aria-sort="ascending|descending">`.
- **States:** `s365-status`, `s365-skel` (loading placeholder bar).
- **Pop-ups:** `s365-overlay` + `s365-modal` + `s365-close`, positioned inside the root. Use `S365.viewport` (top/height of the part
  of the iframe the reader can see) to place them.

### JavaScript helpers (`window.S365`)
| Helper | Does |
|---|---|
| `S365.init('#id')` | start iframe auto-height; returns `{ root, resize() }` |
| `S365.param('team', 'Baylor')`, `S365.num('n', 3, 1, 10)`, `S365.flag('dark')`, `S365.list('ids')` | read settings from the iframe URL (`?n=5&team=TCU`) |
| `S365.loadCsv(url)` | published Google Sheet tab → array of row objects keyed by header; numbers, TRUE/FALSE and m/d/yyyy dates converted |
| `S365.csvUrl(pubId, gid)` | build a published-CSV address |
| `S365.loadSheet(sheetId, gid)` | read a link-shared sheet (no publishing) → row objects |
| `S365.loadJson('metrics/football.json')` | JSON file from the shared SicEm365 repo (or a full https address) |
| `S365.paths.logos`, `S365.paths.headshots` | image folders; default to the shared SicEm365 libraries |
| `S365.logo(team, 'sm'|'md'|'lg', extraClass, fallbackSrc)` | logo `<img>` HTML; a missing logo tries `fallbackSrc` (e.g. ESPN's logo address), then initials |
| `S365.headshot(name, 'sm'|'md'|'lg', src)` | round headshot `<img>` HTML (`headshots/firstname-lastname.jpg`) |
| `S365.slug(name)` | "Texas A&M" → `texas-a-and-m` |
| `S365.fmtDate(d, 'short'|'long')`, `S365.fmtTime(d)`, `S365.until(d)` | "Sat, Sep 5", "6:30 PM CT", "in 3d 4h" |
| `S365.status(el, kind, msg)` | loading / empty / error message |
| `S365.footer(sourceText, build)` | standard footer HTML |
| `S365.esc(text)` | escape text for HTML |
| `S365.isBaylor(team)` | true for Baylor |

### Skeleton to start from
```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SicEm365 · TOOL NAME</title>
<link rel="stylesheet" href="https://jackm365sports-tech.github.io/SicEm365/shared/sicem-theme.css?v=1.0.4">
<script src="https://jackm365sports-tech.github.io/SicEm365/shared/sicem-embed.js?v=1.0.4"></script>
<style>
#my-tool .mt-row { display: flex; align-items: center; gap: var(--s365-3); }
</style>
</head>
<body>
<div class="s365 s365--card" id="my-tool">
  <header class="s365-header">
    <div class="s365-header-main">
      <span class="s365-kicker">Baylor Football</span>
      <h2 class="s365-title">TOOL NAME</h2>
      <div class="s365-meta"><span class="s365-build" data-build></span></div>
    </div>
    <div class="s365-header-side"><a class="s365-brandmark" href="https://www.sicem365.com" target="_blank" rel="noopener">SicEm365</a></div>
  </header>
  <div class="s365-body" data-body></div>
  <div data-footer></div>
</div>
<script>
(() => {
// ---- Settings ----
const APP_BUILD = '1.0.01';
const DATA_URL = '';                       // published CSV of the sheet tab
const COUNT = S365.num('n', 3, 1, 12);     // ?n= in the iframe URL

// ---- Setup ----
const app = S365.init('#my-tool');
const body = app.root.querySelector('[data-body]');
app.root.querySelector('[data-build]').textContent = 'Build ' + APP_BUILD;
app.root.querySelector('[data-footer]').outerHTML = S365.footer('Source: SicEm365');

function render(rows) {
  if (!rows.length) return S365.status(body, 'empty');
  body.innerHTML = rows.slice(0, COUNT).map(r =>
    `<div class="mt-row">${S365.logo(r.Team, 'sm')}<span class="s365-name">${S365.esc(r.Team)}</span></div>`).join('');
}

S365.status(body, 'loading');
S365.loadCsv(DATA_URL).then(render).catch(() => S365.status(body, 'error'));
})();
</script>
</body>
</html>
```

### Before handing the file back, check
- It loads both shared files with the full addresses above (not copies), and calls `S365.init` once.
- No new hex colours; no fonts other than Open Sans.
- It looks right at 380px wide and at 760px wide.
- `APP_BUILD` is set and shown; the file name ends in a version number.
- Loading, empty and error states all show something sensible.
