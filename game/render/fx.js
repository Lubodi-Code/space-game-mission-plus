import Phaser from 'phaser'
import { COMBAT, FX } from '~/game/balance.js'
import { net } from '~/game/net.js'
import { glowBlend } from './blend.js'
import { sfxImpact, sfxHeal } from '~/game/sound.js'
import { LOW_GFX, RENDER_SCALE } from '~/game/quality.js'

// Efectos visuales transitorios. Funciones que reciben `scene`; sin estado propio.

// Cada Text de Phaser crea y sube su propia textura: en una oleada grande eran decenas por segundo.
// Se reciclan por contenido (los premios se repiten: «+6», «+5»…) y hay un tope de textos a la vez.
const MAX_FLOAT_TEXTS = 40
const MAX_POOLED_TEXTS = 80

export function spawnFloatingText(scene, x, y, text, color) {
  // GameScene.create() lo pone en null: al reiniciar, los textos viejos ya están destruidos.
  const pool = scene._floatPool ||= { live: 0, size: 0, free: new Map() }
  if (pool.live >= MAX_FLOAT_TEXTS) return
  const key = `${text}|${color}`
  let t = pool.free.get(key)?.pop()
  if (t) {
    pool.size--
    t.setPosition(x, y - 10).setAlpha(1).setVisible(true).setActive(true)
  } else t = scene.add.text(x, y - 10, text, {
    fontSize: '13px',
    fontFamily: 'monospace',
    color: color,
    fontStyle: 'bold',
    stroke: '#000',
    strokeThickness: 3,
    resolution: RENDER_SCALE,
  }).setOrigin(0.5).setDepth(35)
  pool.live++
  scene.tweens.add({
    targets: t,
    y: y - 10 - FX.floatRise,
    alpha: 0,
    duration: FX.floatTextMs,
    ease: 'Quad.out',
    onComplete: () => {
      pool.live--
      if (pool.size >= MAX_POOLED_TEXTS) { t.destroy(); return }
      pool.size++
      t.setVisible(false).setActive(false)
      if (!pool.free.has(key)) pool.free.set(key, [])
      pool.free.get(key).push(t)
    },
  })
}

// Respuesta visual al comprar una mejora: dos anillos que se expanden, chispas que suben en
// espiral y el nombre de la mejora flotando. Todo en Phaser (sobre el 3D).
export function upgradeBurst(scene, x, y, color, radius, label) {
  const r = Math.max(12, radius)
  for (const [delay, w] of [[0, 3], [120, 1.5]]) {
    const g = scene.add.graphics().setDepth(34).setBlendMode(Phaser.BlendModes.ADD)
    const st = { k: 0 }
    scene.tweens.add({
      targets: st, k: 1, delay, duration: 650, ease: 'Cubic.out',
      onUpdate: () => {
        g.clear()
        g.lineStyle(w, color, 1 - st.k).strokeCircle(x, y, r + st.k * r * 3.2)
        g.fillStyle(color, 0.18 * (1 - st.k)).fillCircle(x, y, r + st.k * r * 1.5)
      },
      onComplete: () => g.destroy(),
    })
  }
  const n = LOW_GFX ? 10 : 18
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2
    const p = scene.add.graphics().setDepth(35).setBlendMode(Phaser.BlendModes.ADD)
    p.fillStyle(i % 3 ? color : 0xffffff, 1).fillCircle(0, 0, 1.6 + Math.random() * 1.6)
    p.setPosition(x + Math.cos(a) * r, y + Math.sin(a) * r)
    scene.tweens.add({
      targets: p,
      x: x + Math.cos(a + 0.9) * r * 2.4,
      y: y + Math.sin(a + 0.9) * r * 2.4 - 26,
      alpha: 0, scale: 0.2,
      duration: 700 + Math.random() * 300, ease: 'Quad.out',
      onComplete: () => p.destroy(),
    })
  }
  const css = '#' + (color >>> 0).toString(16).padStart(6, '0')
  const t = scene.add.text(x, y - r - 10, `▲ ${label || 'MEJORA'}`, {
    fontSize: '14px', fontFamily: 'monospace', fontStyle: 'bold', color: css,
    stroke: '#000', strokeThickness: 4, resolution: RENDER_SCALE,
  }).setOrigin(0.5).setDepth(36).setScale(0.6)
  scene.tweens.add({ targets: t, scale: 1, duration: 220, ease: 'Back.out' })
  scene.tweens.add({ targets: t, y: y - r - 44, alpha: 0, delay: 650, duration: 600, ease: 'Quad.in', onComplete: () => t.destroy() })
}

// Esfera sanadora que nace: anillo que se cierra + destello.
export function orbSpawnFx(scene, x, y) {
  const g = scene.add.graphics().setDepth(33).setBlendMode(Phaser.BlendModes.ADD)
  const st = { k: 0 }
  scene.tweens.add({
    targets: st, k: 1, duration: 420, ease: 'Quad.out',
    onUpdate: () => {
      g.clear()
      g.lineStyle(2, HEAL_ORB_COLOR, 1 - st.k).strokeCircle(x, y, 26 * (1 - st.k) + 4)
      g.fillStyle(0xffffff, 0.6 * (1 - st.k)).fillCircle(x, y, 5 * (1 - st.k) + 1)
    },
    onComplete: () => g.destroy(),
  })
  sfxHeal(x, y)
}

// Curación en curso: una cruz verde que sube desde el edificio.
export function healSparkFx(scene, x, y, r = 10) {
  const g = scene.add.graphics().setDepth(33).setBlendMode(Phaser.BlendModes.ADD)
  g.fillStyle(HEAL_ORB_COLOR, 1)
  g.fillRect(-1, -4, 2, 8)
  g.fillRect(-4, -1, 8, 2)
  g.setPosition(x + (Math.random() - 0.5) * r * 1.6, y + (Math.random() - 0.3) * r)
  scene.tweens.add({ targets: g, y: g.y - 18, alpha: 0, duration: 650, ease: 'Quad.out', onComplete: () => g.destroy() })
}

export function hitFlash(scene, x, y) {
  const fl = scene.add.image(x, y, 'glow')
    .setTint(0xffffff).setBlendMode(glowBlend())
    .setScale(0.08).setDepth(20)
  scene.tweens.add({
    targets: fl, alpha: 0, scale: 0.16, duration: 160,
    onComplete: () => fl.destroy(),
  })
  for (let i = 0; i < 6; i++) {
    const angle = Math.random() * Math.PI * 2
    const dist = 8 + Math.random() * 20
    const p = scene.add.graphics().setDepth(30)
    p.fillStyle(0xffffff, 0.9).fillCircle(0, 0, 1.5 + Math.random() * 2)
    p.setPosition(x, y)
    scene.tweens.add({ targets: p, x: x + Math.cos(angle) * dist, y: y + Math.sin(angle) * dist, alpha: 0, scale: 0.3, duration: 280 + Math.random() * 150, onComplete: () => p.destroy() })
  }
}

export function explosion(scene, x, y, color, radius, kind) {
  if (net.isHost && scene._explQueue) scene._explQueue.push([Math.round(x), Math.round(y), color, Math.round(radius)])
  sfxImpact(x, y, radius / 14)
  if (scene.three) scene.three.explode(x, y, color, radius, kind)

  // Camera shake on zoom or proximity to action (noticeable intensity)
  const cam = scene.cameras?.main
  if (cam) {
    const zoom = cam.zoom
    const camCenterX = cam.worldView.x + cam.worldView.width / 2
    const camCenterY = cam.worldView.y + cam.worldView.height / 2
    const dist = Phaser.Math.Distance.Between(x, y, camCenterX, camCenterY)
    const maxDist = Math.max(cam.worldView.width, cam.worldView.height) * 0.85

    if (dist < maxDist) {
      const proximityFactor = Math.max(0, 1 - dist / maxDist)
      const zoomFactor = Phaser.Math.Percent(zoom, 0.25, 1.0)
      
      const baseIntensity = 0.0025 * (radius / 12)
      const intensity = baseIntensity * (0.5 + 0.5 * zoomFactor) * proximityFactor

      if (intensity > 0.001) {
        const duration = Math.min(350, 150 + radius * 3)
        cam.shake(duration, intensity, true) // Force shake
      }
    }
  }

  // Three ya dibuja fuego, anillo y partículas. Solo el fallback sin capa 3D
  // necesita una señal visual en Phaser.
  if (!scene.three) {
    const ring = scene.add.graphics().setDepth(28).setBlendMode(Phaser.BlendModes.ADD).setPosition(x, y)
    ring.lineStyle(2, color, 0.8).strokeCircle(0, 0, radius * 0.6)
    scene.tweens.add({
      targets: ring, scale: 2.2, alpha: 0,
      duration: FX.explosionMs, ease: 'Quad.out',
      onComplete: () => ring.destroy(),
    })
  }
}

// Aura de plasma: anillo translúcido que se expande y desvanece en el punto de impacto.
export function auraBurst(scene, x, y, color, radius) {
  if (net.isHost && scene._auraQueue) scene._auraQueue.push([Math.round(x), Math.round(y), color, Math.round(radius)])
  const g = scene.add.graphics().setDepth(27).setBlendMode(Phaser.BlendModes.ADD).setPosition(x, y)
  // Aura más tenue y granular: anillos concéntricos en lugar de relleno plano.
  g.lineStyle(2, color, 0.55).strokeCircle(0, 0, radius)
  g.lineStyle(1, color, 0.35).strokeCircle(0, 0, radius * 0.65)
  g.lineStyle(1, color, 0.22).strokeCircle(0, 0, radius * 0.35)
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * Math.PI * 2
    const r = radius * (0.55 + Math.random() * 0.35)
    g.fillStyle(color, 0.35).fillCircle(Math.cos(a) * r, Math.sin(a) * r, 1.5 + Math.random())
  }
  scene.tweens.add({
    targets: g, scale: 1.6, alpha: 0,
    duration: 420, ease: 'Quad.out',
    onComplete: () => g.destroy(),
  })
}

// Pura: dibuja un haz sobre el Graphics `g` (la usan el host y el cliente remoto).
// Estilo "3D": halo exterior ancho, cuerpo de color y núcleo blanco caliente, con
// destello en la boca y flash de impacto — todo con blending ADD del fxGraphics.
// Rayo eléctrico quebrado (Tesla): zigzag que cambia cada frame + halo.
export function drawJagged(g, x1, y1, x2, y2, color, width, a) {
  const dx = x2 - x1; const dy = y2 - y1
  const len = Math.hypot(dx, dy) || 1
  const nx = -dy / len; const ny = dx / len
  const segs = Math.max(4, Math.round(len / 18))
  const pts = [[x1, y1]]
  for (let i = 1; i < segs; i++) {
    const t = i / segs
    const off = (Math.random() - 0.5) * Math.min(22, len * 0.25)
    pts.push([x1 + dx * t + nx * off, y1 + dy * t + ny * off])
  }
  pts.push([x2, y2])
  for (const [w, al, c] of [[width * 4, 0.15, color], [width * 1.6, 0.6, color], [Math.max(1, width * 0.5), 0.95, 0xffffff]]) {
    g.lineStyle(w, c, al * a)
    g.beginPath(); g.moveTo(pts[0][0], pts[0][1])
    for (let i = 1; i < pts.length; i++) g.lineTo(pts[i][0], pts[i][1])
    g.strokePath()
  }
  g.fillStyle(0xffffff, 0.8 * a); fillDot(g, x2, y2, width * 1.6)
}

// Punto relleno barato: abanico de triángulos. fillCircle de Phaser arma ~100 vértices y los
// triangula con earcut en cada llamada; en un impacto de pocos píxeles no se nota la diferencia.
const DOT_SIDES = 12
const DOT = Array.from({ length: DOT_SIDES }, (_, i) => [Math.cos(i / DOT_SIDES * Math.PI * 2), Math.sin(i / DOT_SIDES * Math.PI * 2)])
export function fillDot(g, x, y, r) {
  const ax = x + DOT[0][0] * r, ay = y + DOT[0][1] * r
  for (let i = 1; i < DOT_SIDES - 1; i++) {
    const p = DOT[i], q = DOT[i + 1]
    g.fillTriangle(ax, ay, x + p[0] * r, y + p[1] * r, x + q[0] * r, y + q[1] * r)
  }
}

export function drawBeam(g, x1, y1, x2, y2, color, width, a) {
  g.lineStyle(width * 5, color, a * 0.10); g.lineBetween(x1, y1, x2, y2) // halo difuso
  g.lineStyle(width * 2.4, color, a * 0.30); g.lineBetween(x1, y1, x2, y2) // cuerpo
  g.lineStyle(width, color, a); g.lineBetween(x1, y1, x2, y2)
  g.lineStyle(Math.max(1, width * 0.4), 0xffffff, a * 0.95); g.lineBetween(x1, y1, x2, y2) // núcleo caliente
  // Impacto: doble flash (color + blanco)
  g.fillStyle(color, a * 0.5); fillDot(g, x2, y2, width * 3.2)
  g.fillStyle(0xffffff, a * 0.85); fillDot(g, x2, y2, width * 1.3)
  // Boca del cañón
  g.fillStyle(color, a * 0.6); fillDot(g, x1, y1, width * 1.8)
  g.fillStyle(0xffffff, a * 0.5); fillDot(g, x1, y1, width * 0.8)
}

// Color y pulso de las esferas del Enjambre Sanador (compartido host/cliente).
export const HEAL_ORB_COLOR = 0x7dffd0
export function orbScale(time, i, healing) {
  const base = healing ? 0.17 : 0.13
  return base + 0.05 * Math.sin((time || 0) * 0.009 + i * 1.7)
}

// Cursor de otro jugador: flecha estilizada + anillo pulsante en su color.
export function drawPlayerCursor(g, x, y, color, time) {
  const pulse = 0.5 + 0.25 * Math.sin((time || 0) * 0.008)
  g.lineStyle(1.5, color, pulse * 0.7)
  g.strokeCircle(x, y, 10 + 2 * Math.sin((time || 0) * 0.008))
  g.fillStyle(color, 0.95)
  g.fillTriangle(x, y, x + 11, y + 4.5, x + 4.5, y + 11)
  g.lineStyle(1, 0xffffff, 0.8)
  g.strokeTriangle(x, y, x + 11, y + 4.5, x + 4.5, y + 11)
}

// Marcador de spawn (círculo rojo expansivo). Extraído para usar desde host y cliente.
export function spawnMarker(scene, x, y) {
  const marker = scene.add.graphics().setDepth(14).setPosition(x, y)
  marker.lineStyle(2, 0xff5566, 0.7)
  marker.strokeCircle(0, 0, 12)
  marker.fillStyle(0xff5566, 0.15)
  marker.fillCircle(0, 0, 12)
  scene.tweens.add({
    targets: marker, alpha: 0, scale: 1.8, duration: 500, ease: 'Quad.out',
    onComplete: () => marker.destroy(),
  })
}

export function drawFx(scene, delta) {
  const g = scene.fxGraphics
  g.clear()
  for (let i = scene.lasers.length - 1; i >= 0; i--) {
    const l = scene.lasers[i]
    l.ttl -= delta
    if (l.ttl <= 0) {
      scene.lasers.splice(i, 1)
      continue
    }
    const a = Math.min(1, l.ttl / COMBAT.laserTtlMs)
    if (l.jag) drawJagged(g, l.x1, l.y1, l.x2, l.y2, l.color, l.width ?? 2, a)
    else drawBeam(g, l.x1, l.y1, l.x2, l.y2, l.color, l.width ?? 2.5, a)
  }
  scene.epSystem.draw(g)
}
