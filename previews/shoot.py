import asyncio
from playwright.async_api import async_playwright
BASE = 'https://jackm365sports-tech.github.io/SicEm365/baylor-head-to-head-20.html'
CASES = [('qb-lagway-vs-rb-knighten', '?a=dj-lagway-s=2026&b=zz-test-rb1-s=2026'),
         ('wr-brown-vs-qb-robertson', '?a=zz-test-wr-s=2026&b=sawyer-robertson-s=2025'),('qb-manning-vs-lagway', '?a=arch-manning-s=2026&b=dj-lagway-s=2026'),
         ('mixed-te-vs-rb', '?a=zz-test-te&b=zz-test-rb1'),
         ('wr-2025-vs-2026', '?a=zz-test-wr-s=2025&b=zz-test-wr-s=2026'),
         ('k-vs-p', '?a=zz-test-k&b=zz-test-p'),
         ('aranda-baylor-vs-traylor-utsa', '?a=dave-aranda&b=jeff-traylor-utsa')]
WIDTHS = [('desktop', 720), ('phone', 390), ('small-phone', 320)]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for wname, w in WIDTHS:
            ctx = await b.new_context(viewport={'width': w + 32, 'height': 800}, device_scale_factor=2)
            pg = await ctx.new_page()
            for name, q in CASES:
                html = f'<body style="margin:0;padding:16px;background:#f4f4f4;font-family:sans-serif"><div style="width:{w}px">' \
                       f'<iframe id="f" src="{BASE}{q}" style="width:100%;aspect-ratio:2/1;border:0;display:block"></iframe></div></body>'
                await pg.set_content(html)
                await pg.wait_for_timeout(6000)
                await (await pg.query_selector('#f')).screenshot(path=f'previews/{wname}-{name}.png')
                print('ok', wname, name)
            await ctx.close()
        await b.close()
asyncio.run(main())
