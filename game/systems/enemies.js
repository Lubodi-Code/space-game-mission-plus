import Phaser from 'phaser'
import { gameState } from '~/game/gameState.js'
import { spawnFloatingText, explosion } from '~/game/render/fx.js'
import { IS_TOUCH } from '~/game/quality.js'
import { explosionColor } from '~/game/meta/cosmetics.js'

// Loop de enemigos: grid espacial + update por enemigo + barras de HP en lote. delta en MS.
export function updateEnemies(scene, delta) {
  const dt = delta / 1000
  gameState.enemiesAlive = scene.enemies.length

  // Poblar grid espacial para consultas O(1) de vecindad.
  scene.enemyGrid.clear()
  for (const e of scene.enemies) if (!e.dead) scene.enemyGrid.insert(e)

  const mg = scene.meteorGrid
  mg.clear()
  mg.maxRadius = 0
  for (const m of scene.meteorites) {
    if (m.depleted) continue
    mg.insert(m)
    mg.maxRadius = Math.max(mg.maxRadius, m.radius || 26)
  }

  let anyDead = false
  for (let i = scene.enemies.length - 1; i >= 0; i--) {
    const e = scene.enemies[i]
    e.update(dt, scene.world, scene.time.now)
    if (e.dead) anyDead = true
  }
  // Una sola compactación en el mismo arreglo (varios sistemas guardan la referencia).
  if (anyDead) {
    let n = 0
    for (const e of scene.enemies) if (!e.dead) scene.enemies[n++] = e
    scene.enemies.length = n
  }

  // Barras de HP en lote (un solo Graphics para todos).
  const g = scene.enemyBars
  g.clear()
  for (const e of scene.enemies) {
    if (e.dead || e.hp >= e.maxHp) continue
    const w = 14 * e.def.scale
    const frac = Math.max(0, e.hp / e.maxHp)
    const by = e.y - 12 * e.def.scale
    g.fillStyle(0x000000, 0.6).fillRect(e.x - w / 2 - 1, by - 1, w + 2, 4)
    g.fillStyle(0xff5566, 1).fillRect(e.x - w / 2, by, w * frac, 2)
  }
}

export function nearestStructure(scene, x, y) {
  let best = null
  let bestD = Infinity
  for (const s of scene.structures) {
    if (s.dead) continue
    const d = Phaser.Math.Distance.Between(x, y, s.x, s.y)
    if (d < bestD) {
      bestD = d
      best = s
    }
  }
  return best
}

export function killEnemy(scene, e) {
  if (e.dead) return
  e.dead = true
  gameState.kills++
  if (e.def.boss && scene.runStats?.bosses != null) scene.runStats.bosses++
  gameState.minerals = Math.min(gameState.mineralsCap, gameState.minerals + e.def.reward)
  if (!IS_TOUCH || e.def.boss) spawnFloatingText(scene, e.x, e.y, `+${e.def.reward}`, '#49e07a') // móvil: solo jefes
  explosion(scene, e.x, e.y, explosionColor(e.def.color), 14 * e.def.scale)
  e.destroy()
  // Colmena: se divide en drones (los drones no tienen deathSpawn, no se encadena).
  const ds = e.def.deathSpawn
  if (ds && scene.world?.spawnSmallShip) {
    for (let i = 0; i < ds.count; i++) {
      const a = (i / ds.count) * Math.PI * 2 + Math.random() * 0.5
      scene.world.spawnSmallShip(ds.type, e.x + Math.cos(a) * ds.radius, e.y + Math.sin(a) * ds.radius)
    }
  }
}
