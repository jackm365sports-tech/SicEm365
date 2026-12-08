import asyncio
from playwright.async_api import async_playwright
BASE = 'https://jackm365sports-tech.github.io/SicEm365/Team-Conference-Comparison-4.html'
CASES = [('baylor-vs-tcu-baseball', '?type=program&a=baylor&b=tcu&sport=base'), ('baylor-vs-texas-soccer', '?type=program&a=baylor&b=texas&sport=soc'), ('big12-vs-sec-baseball', '?type=conf&a=big-12&b=sec&sport=base'), ('baylor-vs-tcu-baseball-2023', '?type=program&a=baylor&b=tcu&sport=base&year=2023')]
WIDTHS = [('desktop', 720), ('phone', 390)]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for wname, w in WIDTHS:
            ctx = await b.new_context(viewport={'width': w + 32, 'height': 800}, device_scale_factor=2)
            pg = await ctx.new_page()
            for name, q in CASES:
                html = f'<body style="margin:0;padding:16px;background:#f4f4f4;font-family:sans-serif"><div style="width:{w}px">' \
                       f'<iframe id="f" src="{(BASE + q) if q != 'PC' else 'https://jackm365sports-tech.github.io/SicEm365/Player-Coach-Comparison-29.html?a=sonny-dykes-tcu&b=dave-aranda'}" style="width:100%;aspect-ratio:2/1;border:0;display:block"></iframe></div></body>'
                await pg.set_content(html)
                await pg.wait_for_timeout(6000)
                await (await pg.query_selector('#f')).screenshot(path=f'previews/{wname}-{name}.png')
            await ctx.close()
        await b.close()
import urllib.request
try:
    t = urllib.request.urlopen('https://docs.google.com/spreadsheets/d/e/2PACX-1vSLYutPLmXzuAGDxJrLFkQARiYvIVZgVShebS7htpENK4XRKxPNQ0cXOwM5nWqIYhcwBRCTsBiyHeOl/pub?single=true&output=csv&gid=5', timeout=30).read()[:300]
except Exception as e:
    t = repr(e).encode()
open('previews/titles.txt', 'wb').write(t)
asyncio.run(main())
