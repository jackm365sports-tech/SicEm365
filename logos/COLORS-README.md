# Team colors (`colors.json`)

Keyed by logo file name (same names as the files in this folder).

- **Every FBS school (2026 lineup: Power 4, Group of 6, Notre Dame, UConn)** has official colors from its brand standards:
  `"texas": {"primary": "#bf5700", "secondary": "#ffffff"}`
- **Everyone else (FCS and below)** is just ESPN's team color (one value): `"north-alabama": "#000000"`.
  To make one official, replace it with the `{"primary": ..., "secondary": ...}` form.

Embeds use `primary`. Fix a wrong color by editing this file; every embed picks it up.

## Conferences

Conference logos live here too, under short names: `acc`, `american`, `big-12`, `big-ten`, `sec`, `pac-12`,
`mountain-west`, `sun-belt`, `mac`, `conference-usa`, `big-east`, `wcc`, `atlantic-10`, `missouri-valley` (also used
for the MVFC), `socon`, `swac`, `meac`, `ovc`, `nec`, `caa`, `ivy-league`, `maac`, `asun`, `summit-league`,
`patriot-league`, `wac`, `uac`, `pioneer`, `big-sky`, `big-south`, `big-west`, `horizon`, `southland`, `america-east`,
`fbs-independents`, `fcs-independents`. Full names ("Big 12 Conference", "Southeastern Conference") point to the
right file automatically. Their colors in `colors.json` were taken from each logo.
