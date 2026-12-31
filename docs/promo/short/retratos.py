"""Retrato transparente de cada torreta con el modelo 3D del juego → tomas/retrato_<key>.png"""
import base64
from playwright.sync_api import sync_playwright
from navegador import abrir, AQUI
JS = r"""async (keys) => {
  const { createStructureModel } = await import('/_nuxt/game/three/structureModels.js')
  const { structureByKey } = await import('/_nuxt/game/balance.js')
  const T = window.__PHASER_GAME__.scene.getScene('Game').three
  const cv = document.createElement('canvas')
  const R = new T.renderer.constructor({ canvas: cv, alpha: true, antialias: true, preserveDrawingBuffer: true })
  R.setSize(700, 700, false); R.setClearColor(0, 0); R.toneMapping = T.renderer.toneMapping; R.toneMappingExposure = T.renderer.toneMappingExposure
  const out = {}
  for (const k of keys) {
    const d = structureByKey(k)
    const sc = new T.scene.constructor()
    T.scene.traverse((o) => { if (o.isLight) sc.add(o.clone()) })
    const m = createStructureModel({ role: d.role, sides: d.sides, size: 10, color: d.color, isCore: false })
    const u = m.userData; u.setPowered(true); u.setBuilding(1); u.setAim(-Math.PI / 2 + 0.5)
    for (let i = 0; i < 20; i++) u.update(0.016, 1000 + i * 90)
    sc.add(m)
    const cam = T.camera.clone(); const L = 21
    cam.left = -L; cam.right = L; cam.top = -L; cam.bottom = L
    const a = 0.72, h = 600
    cam.position.set(0, h * Math.tan(a) - 6, h); cam.rotation.set(-a, 0, 0); cam.near = 0.1; cam.far = 4000
    cam.updateProjectionMatrix(); cam.updateMatrixWorld(true)
    R.render(sc, cam)
    out[k] = cv.toDataURL('image/png').split(',')[1]
  }
  return out
}"""
with sync_playwright() as p:
    b, pg = abrir(p)
    for k, d in pg.evaluate(JS, ['laser', 'missile', 'cryo', 'mortar', 'railgun', 'tesla', 'flak']).items():
        (AQUI / 'tomas' / f'retrato_{k}.png').write_bytes(base64.b64decode(d))
    b.close()
