"""Abre el juego (dev) en Edge/Chromium con GPU y deja lista la escena para arena.js."""
import os, time, pathlib
AQUI = pathlib.Path(__file__).parent
URL = os.environ.get('SG_URL', 'http://localhost:3030/')

def abrir(p, w=540, h=960, escala=2):
    b = p.chromium.launch(channel='msedge', headless=True, args=['--use-angle=d3d11', '--ignore-gpu-blocklist', '--mute-audio'])
    pg = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=escala).new_page()
    pg.on('pageerror', lambda e: print('ERROR', e, flush=True))
    pg.add_init_script("localStorage.setItem('sgmp_tutorial_done','1');localStorage.setItem('sgmp_quality','high')")
    pg.goto(URL, wait_until='load', timeout=120000)
    pg.wait_for_function("[...document.querySelectorAll('button')].some(b=>b.textContent.trim()==='JUGAR')", timeout=120000)
    time.sleep(2)
    pg.evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='JUGAR').click()")
    pg.wait_for_function("(()=>{const s=window.__PHASER_GAME__?.scene?.getScene('Game');return s&&s.core&&s.three?.meteorGeo})()", timeout=120000)
    time.sleep(3)
    pg.add_script_tag(path=str(AQUI / 'arena.js'))
    return b, pg
