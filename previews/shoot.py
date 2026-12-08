import asyncio
from playwright.async_api import async_playwright
BASE = 'https://jackm365sports-tech.github.io/SicEm365/baylor-head-to-head-24.html'
CASES = [('dykes-vs-aranda', '?a=sonny-dykes-tcu&b=dave-aranda'), ('traylor-vs-aranda', '?a=jeff-traylor&b=dave-aranda')]
WIDTHS = [('desktop', 720), ('phone', 390), ('small-phone', 360)]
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
                fr = pg.frames[1]
                info = await fr.evaluate("JSON.stringify({dpr: devicePixelRatio, t: [...document.querySelectorAll('#h2h .hh-track')].map(t=>{const r=t.getBoundingClientRect();return [t.style.height,t.style.transform,+r.top.toFixed(3),+r.height.toFixed(3)]})})")
                open(f'previews/{wname}-{name}.txt','w').write(info)
                print('ok', wname, name)
            if wname == 'phone':
                d = await b.new_page(viewport={'width': 390, 'height': 195}, device_scale_factor=2)
                await d.goto(BASE + CASES[0][1]); await d.wait_for_timeout(6000)
                await d.screenshot(path='previews/direct-phone.png')
                await d.close()
            await ctx.close()
        await b.close()
asyncio.run(main())
