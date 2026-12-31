"""Corre una ronda sin grabar y muestra el resultado. Uso: simular.py laser [horda]"""
import sys, json
from playwright.sync_api import sync_playwright
from navegador import abrir
key = sys.argv[1]; horda = sys.argv[2] if len(sys.argv) > 2 else 'mixta'
with sync_playwright() as p:
    b, pg = abrir(p)
    r = pg.evaluate("""async ([key, horda]) => { const a = await window.arena({ key, horda: horda === 'mixta' ? horda : +horda }); const t0 = Date.now()
      const tl = []
      while (a.alive() && (a.left() || a.sim < 3000) && a.sim < 90000 && Date.now() - t0 < 70000) { a.step(); if (Math.round(a.sim / 16.667) % 300 === 0) { tl.push([Math.round(a.sim/1000), a.kills, a.alive()]); await new Promise(r => setTimeout(r)) } }
      return { key, bajas: a.kills, seg: +(a.sim/1000).toFixed(1), vivas: a.alive(), restan: a.left(), tl: tl.map(x=>x.join('/')).join(' ') } }""", [key, horda])
    pg.screenshot(path=str(__import__('os').environ.get('SHOT', '')) or None) if __import__('os').environ.get('SHOT') else None
    print(json.dumps(r), flush=True)
    b.close()
