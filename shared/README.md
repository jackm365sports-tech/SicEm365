# SicEm365 shared theme (v1.0.4)

The common look and plumbing for every SicEm365 HTML tool built from December 2026 on.
Older tools (depth chart, transfer portal tracker, standings pages, lineup tester) keep
their own styles until they are switched over.

| File | Goes where | What it does |
|---|---|---|
| `sicem-theme.css` | inside every tool | Colours, fonts, header, cards, buttons, badges, tables, logo/headshot sizes, the four standard shapes |
| `sicem-embed.js` | inside every tool | iframe auto-height, URL settings (`?n=3`), Google Sheet loading, logo/headshot lookup, Central-time dates |
| `sicem-host.js` | on the **SicEm365.com article page / site template**, once | Sizes every SicEm365 iframe to its content. Also handles the transfer portal tracker's older `tp27` messages |
| `starter-embed.html` | copy for each new tool (works from any folder, or inside an AI chat preview) | Blank tool with header, body, footer, build number and data loading already wired up |
| `AI-BRIEF.md` | paste into any AI chat (ChatGPT, Gemini, Claude…) | Rules, class list, helpers and a starting skeleton so any AI builds tools the SicEm365 way |
| `style-guide.html` | open in a browser | Every piece of the theme on one page, for reference |

## Colours
Tools use **Baylor's colours** (`--s365-green` #154734, `--s365-gold` #FFB81C) so school logos look at home.
**SicEm365's company colours** (`--s365-brand-green` #084A34, `--s365-brand-gold` #FEBE10) are only for
SicEm365 marks: the footer link, the `s365-brandmark` tag in a header corner, and the loading dot.

## Who hosts what
SicEm365 tools live in several repos (each person hosts their own tools), but there is **one copy of the shared
theme**, here in `jackm365sports-tech/SicEm365`. Every tool, in any repo, links to it with the full address:
`https://jackm365sports-tech.github.io/SicEm365/shared/sicem-theme.css?v=1.0.4` and `https://jackm365sports-tech.github.io/SicEm365/shared/sicem-embed.js?v=1.0.4`.
- **Don't copy the shared files into other repos.** Linking means one fix reaches every tool.
- **Logos:** every tool uses the logo library in this repo by default. Coworkers send missing logos here to be added.
- **Headshots:** default to this repo's `headshots/`; a tool in another repo can use its own folder with
  `S365.paths.headshots = 'headshots/';`.
- **The host script** on SicEm365.com covers every embed, whatever repo it comes from.
- Coworkers using another AI chat: paste `AI-BRIEF.md` into the chat first.
- Because other people's tools depend on these files, never rename or move them; follow the versioning rules below.

## Starting a new tool
1. Copy `shared/starter-embed.html`, rename it, and upload it to your repo when it's done (`baylor-upcoming-games-1.html`).
2. Pick the shape on the root element: `s365--strip`, `s365--card`, `s365--media` or `s365--page`.
3. Set the Settings block (title, data URL, build number starting at `1.0.01`).
4. Use the theme variables (`var(--s365-green)`, `var(--s365-gold)` …) in the tool's own CSS, never new hex codes.

## Standard shapes
Small embeds keep the **same shape at every screen width**, like an image: on a phone they get smaller, not taller.

| Shape | Use for | Shape on every screen |
|---|---|---|
| `s365--strip` | upcoming games, stat leaders | fixed **3:1** |
| `s365--card` | player card, head-to-head | fixed ratio set per tool (add `s365--fixed`; 4:3 unless changed) |
| `s365--media` | photo carousel | fixed **16:9** (or `s365--4x3`, `s365--1x1`) |
| `s365--page` | trackers, game day guide, matchup pages | not fixed: height follows the content |

Inside a fixed shape, size everything in `u` (one design pixel): `font-size: calc(15 * var(--u))`.
A tool can switch to a phone layout under 520px wide while keeping the same shape.
Rows of items always show **at least two** fully on screen; extra items swipe in from the right, with the next one peeking in.
In the article, give the iframe the same ratio, and it needs no height:
`style="width:100%;aspect-ratio:3/1;border:0"`.

## Logos and headshots
`S365.logo('Texas A&M', 'lg')` turns the name into the file name (`logos/texas-a-and-m.png`).
Rules: lowercase, spaces become hyphens, `&` becomes `and`, apostrophes and periods drop, "St." becomes "state".
If a file is missing it tries `.svg`/`.png`, then shows the team's initials instead of a broken image.
Names that don't follow the rule (BYU, UCF, Ole Miss, …) live in `S365.logoAlias` in `sicem-embed.js`. Add to it as needed.
Headshots: `headshots/firstname-lastname.jpg`.

## Installing the host script on SicEm365.com
Add once to the site template (or to each article that has an embed):

```html
<script src="https://jackm365sports-tech.github.io/SicEm365/shared/sicem-host.js" defer></script>
```

If the CMS only allows inline code, paste the whole file between `<script>` and `</script>`.
It is safe on pages with no embeds and safe to include twice. Once it is live, the transfer portal
tracker's current snippet can be removed (test one article first).

## Changing the shared files
A change here reaches every tool that loads the file, so:
- Bump the version at the top of the file and in `?v=` where tools load it (that also clears caches).
- Small fixes and new classes are fine at any time.
- Anything that would change how existing tools look goes into a new file (`sicem-theme-v2.css`) instead.
