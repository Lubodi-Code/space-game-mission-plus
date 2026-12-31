"""Graba una ronda sin HUD a tomas/<nombre>.mp4 y sus datos a tomas/<nombre>.json.
Uso: grabar.py <torreta> <mixta|cantidad> <nombre> [pasos por cuadro=4] [zoom=2.45]"""
import sys, json, subprocess, base64
from playwright.sync_api import sync_playwright
import imageio_ffmpeg
from navegador import abrir, AQUI
key, horda, nombre = sys.argv[1:4]
pasos = int(sys.argv[4]) if len(sys.argv) > 4 else 4
zoom = float(sys.argv[5]) if len(sys.argv) > 5 else 2.45
out = AQUI / 'tomas'; out.mkdir(exist_ok=True)
ff = subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', '60', '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-pix_fmt', 'yuv420p', '-threads', '4', str(out / f'{nombre}.mp4')], stdin=subprocess.PIPE)

JS = r"""async ([key, horda, pasos, zoom]) => {
  const a = await window.arena({ key, horda: horda === 'mixta' ? horda : +horda, zoom })
  const cv = new OffscreenCanvas(1080, 1920), c = cv.getContext('2d')
  const three = a.s.three, dibujar = three.render.bind(three)
  const cuadros = []
  let cola = 0, fallo = null
  const t0 = Date.now()
  const fin = () => !a.alive() || (!a.left() && a.sim > 3000)
  for (let extra = 0; extra < 54;) {              // 0,9 s más después del final
    for (let i = 0; i < pasos; i++) {
      three.render = i === pasos - 1 ? dibujar : () => {} // los pasos intermedios no se dibujan
      a.step()
    }
    if (fin()) extra++
    c.fillStyle = '#000'; c.fillRect(0, 0, 1080, 1920)
    c.drawImage(three.renderer.domElement, 0, 0, 1080, 1920)
    c.drawImage(a.g.canvas, 0, 0, 1080, 1920)
    cuadros.push([a.kills, a.alive(), a.left()])
    const b = await cv.convertToBlob({ type: 'image/jpeg', quality: 0.95 })
    await window.cuadro(await new Promise((ok) => { const f = new FileReader(); f.onload = () => ok(f.result.slice(f.result.indexOf(',') + 1)); f.readAsDataURL(b) }))
    if (Date.now() - t0 > 520000) { fallo = 'tiempo'; break }
  }
  return { key, horda, pasos, fallo, color: a.def.css, nombre: a.def.label, segSim: a.sim / 1000, bajas: a.kills, vivas: a.alive(), restan: a.left(), aparecieron: a.spawned, cuadros, eventos: a.ev }
}"""
with sync_playwright() as p:
    b, pg = abrir(p)
    pg.expose_function('cuadro', lambda d: ff.stdin.write(base64.b64decode(d)) and None)
    r = pg.evaluate(JS, [key, horda, pasos, zoom])
    b.close()
ff.stdin.close(); ff.wait()
(out / f'{nombre}.json').write_text(json.dumps(r), encoding='utf-8')
print({k: v for k, v in r.items() if k not in ('cuadros', 'eventos')}, len(r['cuadros']), 'cuadros', len(r['eventos']), 'eventos', flush=True)
