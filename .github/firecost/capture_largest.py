"""Capture frames for the homepage Cost of Fire animation.

Finds the top 2026 fire in the live fires.json (by cost, or by acres with RANK=ac), records its perimeter growing,
then a camera pull-back from the fire to the whole country, then the national map filling in through the season. Writes JPEG frames and meta.json.
Usage: python capture_largest.py OUT_DIR
"""
import asyncio, json, os, sys, urllib.request
from playwright.async_api import async_playwright

OUT = sys.argv[1]
URL = 'https://redstonegis.com/FireCost/'
HIDE = '#lstat,#title,.maplibregl-ctrl-bottom-right,.maplibregl-ctrl-top-right,#hint3d{display:none!important}'
IDLE = "() => window.__map && __map.loaded() && __map.areTilesLoaded()"
# The page keeps its map in a closure, so keep a handle on it as it is created.
GRAB = """(() => { let lib;
  Object.defineProperty(window, 'maplibregl', {configurable: true, get() { return lib; }, set(v) {
    const M = v.Map; v.Map = class extends M { constructor(o) { super(o); window.__map = this; } }; lib = v; }});
})();"""


RANK = os.environ.get('RANK', 'cost')


def largest():
    req = urllib.request.Request(URL + 'fires.json', headers={'User-Agent': 'redstonegis-capture'})
    fires = json.load(urllib.request.urlopen(req, timeout=120))
    fires = [f for f in fires if f.get('po')]
    return max(fires, key=lambda f: f.get(RANK) or 0)


async def settle(pg, ms=8000):
    try:
        await pg.wait_for_function(IDLE, timeout=ms)
    except Exception:
        pass
    await pg.wait_for_timeout(250)


async def main():
    fire = largest()
    print('top fire by', RANK, fire['id'], fire['name'], fire['st'], fire['ac'], fire.get('cost'))
    for d in ('fire', 'zoom', 'nat'):
        os.makedirs(f'{OUT}/{d}', exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=[
            '--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width': 1600, 'height': 1000})
        await pg.add_init_script(GRAB)
        pg.on('pageerror', lambda e: print('PAGEERROR', e))
        await pg.goto(URL + '#' + fire['id']); await pg.wait_for_timeout(4000)
        await pg.click('#enter')
        try:
            await pg.wait_for_selector('#veil.out', timeout=60000)
        except Exception as e:
            print('veil wait', e)
        await pg.wait_for_timeout(3000)
        if await pg.get_attribute('#play', 'aria-label') == 'Pause':
            await pg.click('#play')
        if await pg.is_checked('#tOrb'):
            await pg.uncheck('#tOrb')
        await pg.add_style_tag(content=HIDE)
        print('showing', await pg.inner_text('#fname'))
        stage = pg.locator('.stage')
        n = int(await pg.get_attribute('#scrub', 'max')) + 1

        async def step(i):
            await pg.evaluate("i=>{const s=document.querySelector('#scrub');s.value=i;s.dispatchEvent(new Event('input',{bubbles:true}))}", i)

        # 1. the fire growing, with the camera turning like the page's Rotate mode (3.2 degrees a second)
        for i in range(n):  # warm every layer once
            await step(i); await settle(pg, 6000)
        await step(n - 1); await pg.wait_for_timeout(20000)
        FPS, TURN = 24, 3.2
        plan = [(i, 10 if i == 0 else 37 if i == n - 1 else 3) for i in range(n)]
        b0 = await pg.evaluate('window.__map.getBearing()')
        k = 0
        for i, frames in plan:
            await step(i); await settle(pg, 8000); await pg.wait_for_timeout(800)
            for _ in range(frames):
                await pg.evaluate('b => window.__map.setBearing(b)', b0 + TURN * k / FPS)
                await settle(pg, 4000)
                await stage.screenshot(path=f'{OUT}/fire/f{k:04d}.jpg', quality=90, type='jpeg')
                k += 1
        n = k
        print('fire frames', n)

        # 2. pull the camera back from the fire to the lower 48
        await pg.add_style_tag(content='#deck{visibility:hidden!important}')
        cam = await pg.evaluate("""() => {
          const map = window.__map, c = map.getCenter(), t = map.cameraForBounds([[-125, 24], [-66, 50]], {padding: 40});
          return {a: {lng: c.lng, lat: c.lat, z: map.getZoom(), p: map.getPitch(), b: map.getBearing()},
                  e: {lng: t.center.lng, lat: t.center.lat, z: t.zoom}};
        }""")
        print('camera', cam)
        z = 40
        for k in range(z):
            await pg.evaluate("""([a, e, t]) => {
              const map = window.__map, s = t * t * (3 - 2 * t), q = 1 - Math.pow(1 - t, 1.6);
              map.jumpTo({center: [a.lng + (e.lng - a.lng) * s, a.lat + (e.lat - a.lat) * s],
                          zoom: a.z + (e.z - a.z) * q, pitch: a.p * (1 - s), bearing: a.b * (1 - s)});
            }""", [cam['a'], cam['e'], k / (z - 1)])
            await settle(pg)
            await stage.screenshot(path=f'{OUT}/zoom/z{k:03d}.jpg', quality=90, type='jpeg')
        print('zoom frames', z)

        # 3. the national map, circles sized by fire acres, filling in through the season
        await pg.click('#all'); await pg.wait_for_timeout(3000)
        if RANK == 'ac':
            await pg.select_option('#sizeBy', 'ac'); await pg.wait_for_timeout(2000)
        await pg.add_style_tag(content='#deck{visibility:visible!important}')
        circle = await pg.evaluate("""id => {
          const s = document.querySelector('.stage').getBoundingClientRect();
          const c = document.querySelector(`#nat circle[data-id="${id}"]`);
          if (!c) return null; const r = c.getBoundingClientRect();
          return {x: r.left - s.left + r.width / 2, y: r.top - s.top + r.height / 2, r: r.width / 2};
        }""", fire['id'])
        await stage.screenshot(path=f'{OUT}/national_full.jpg', quality=90, type='jpeg')
        m = int(await pg.get_attribute('#scrub', 'max')) + 1
        k = max(1, -(-m // 40)); idx = list(range(0, m, k))
        if idx[-1] != m - 1:
            idx.append(m - 1)
        for j, i in enumerate(idx):
            await step(i); await pg.wait_for_timeout(500)
            await stage.screenshot(path=f'{OUT}/nat/n{j:03d}.jpg', quality=90, type='jpeg')
        print('national frames', len(idx), 'of', m)
        meta = dict(fire_mode='spin', fire=fire, circle=circle, camera=cam, fire_frames=n, zoom_frames=z, nat_frames=len(idx))
        json.dump(meta, open(f'{OUT}/meta.json', 'w'), indent=1)
        await b.close()

asyncio.run(main())
