// Arena del short: una línea de torretas iguales contra una horda. Se inyecta en la página del
// juego (dev) y avanza la simulación REAL cuadro a cuadro con reloj y azar fijos: el video sale
// fluido aunque la máquina vaya lenta y repetir una ronda da el mismo resultado.
window.arena = async ({ key, seed = 7, horda = 'mixta', n = 10, zoom = 2.45 }) => {
  const g = window.__PHASER_GAME__, s = g.scene.getScene('Game'), gs = window.__GAMESTATE__
  g.loop.stop()
  const { createStructure } = await import('/_nuxt/game/structures/StructureRegistry.js')
  const waves = await import('/_nuxt/game/systems/waves.js')
  const { structureByKey } = await import('/_nuxt/game/balance.js')
  let r = seed * 7919 + 13
  Math.random = () => { r = (r * 1664525 + 1013904223) >>> 0; return r / 4294967296 }
  let T = 100000
  performance.now = () => T

  // Escenario limpio, lejos del núcleo.
  const X = s.core.x, Y = s.core.y + 2300
  for (const m of [...s.meteorites]) {
    if (Math.abs(m.x - X) < 420 && Math.abs(m.y - Y) < 1500) { m.depleted = true; m.container?.setVisible(false) }
  }
  s.recomputeNetwork = () => {}
  s.wave.state = 'clearing'; s.wave.queue = []
  gs.energyMax = gs.energy = 1e9
  s.minimap && (s.minimap.collapsed = true)
  s.cam.setBounds(-1e5, -1e5, 2e5, 2e5)
  s.cam.setZoom(zoom)
  s.cam.centerOn(X, Y - 185)

  const ev = [] // [ms de simulación, tipo] para montar el audio después
  let sim = 0
  const log = (k) => ev.push([Math.round(sim), k])
  const turrets = []
  const W = 372
  for (let i = 0; i < n; i++) {
    const t = createStructure(key, X - W / 2 + W * i / (n - 1), Y, s)
    t.building = false; t.buildBar?.setVisible(false); t.setPowered(true)
    t.aimAngle = -Math.PI / 2
    t.fireTimer = 200 + i * 90 // no disparan todas en el mismo instante
    for (const f of ['fire', 'fireLaser', 'fireMissile']) {
      if (typeof t[f] === 'function') { const o = t[f].bind(t); t[f] = (...a) => { log('tiro'); return o(...a) } }
    }
    const d = t.destroy.bind(t); t.destroy = () => { if (!t.dead) log('cae'); d() }
    s.structures.push(t); turrets.push(t)
  }
  let kills = 0
  const ok = s.world.killEnemy
  s.world.killEnemy = (e) => { if (!e.dead) { kills++; log(e.radius > 14 ? 'bajaG' : 'baja') } return ok(e) }
  const fb = s.epSystem.fireBeam.bind(s.epSystem); s.epSystem.fireBeam = (o) => { log('rayoE'); return fb(o) }
  const sm = s.epSystem.spawnMissile.bind(s.epSystem); s.epSystem.spawnMissile = (o) => { log('misilE'); return sm(o) }

  const spawn = (type, x, y) => {
    waves.spawnEnemy(s, type, 0)
    const e = s.enemies[s.enemies.length - 1]
    e.x = x; e.y = y; e.heading = Math.PI / 2; e.vy = e.maxSpeed
    return e
  }
  s.wave.dirs = [0]
  // Horda mixta: igual para todas las torretas, cada vez más densa y con naves más duras.
  const FASES = [
    [0, ['grunt', 'grunt', 'runner']],
    [7, ['grunt', 'runner', 'skirmisher', 'kamikaze']],
    [14, ['grunt', 'runner', 'brute', 'skirmisher', 'hunter', 'prism']],
    [22, ['grunt', 'brute', 'saboteur', 'bomber', 'phantom', 'kamikaze']],
    [32, ['brute', 'warden', 'hive', 'bomber', 'aegis', 'hunter', 'grunt']],
  ]
  let acc = 0, spawned = 0, boss = 0
  const rx = () => X + (Math.random() - 0.5) * 400
  if (horda === 'mixta') for (let i = 0; i < 45; i++) { spawn(FASES[0][1][i % 3], rx(), Y - 330 - Math.random() * 420); spawned++ }
  else for (let i = 0; i < horda; i++) { spawn(i % 3 ? 'grunt' : 'runner', X + (Math.random() - 0.5) * 430, Y - 330 - Math.pow(Math.random(), 0.8) * 1500); spawned++ }

  const alive = () => turrets.filter((t) => !t.dead).length
  const step = () => {
    const t = sim / 1000
    if (horda === 'mixta') {
      acc += (5 + t * 0.9) / 60
      const pool = FASES.filter((f) => f[0] <= t).pop()[1]
      while (acc >= 1) { acc--; spawn(pool[Math.floor(Math.random() * pool.length)], rx(), Y - 640 - Math.random() * 60); spawned++ }
      if (t > 26 + boss * 14) { boss++; spawn('mothership', X + (Math.random() - 0.5) * 200, Y - 720); spawned++ }
    }
    const live = turrets.filter((q) => !q.dead)
    for (const e of s.enemies) {
      e.retargetTimer = 1e9
      if (e.target && !e.target.dead && live.includes(e.target)) continue
      let best = null, bd = Infinity
      for (const q of live) { const d = (q.x - e.x) ** 2 + (q.y - e.y) ** 2; if (d < bd) { bd = d; best = q } }
      e.target = best || { x: X, y: Y + 900, radius: 10, dead: false, damage() {} }
    }
    gs.energy = 1e9; s.wave.elapsed = 0; gs.minerals = 0
    T += 1000 / 60; sim += 1000 / 60
    g.step(T, 1000 / 60)
  }
  const def = structureByKey(key)
  return {
    s, g, X, Y, turrets, ev, step, alive, def,
    get kills() { return kills }, get sim() { return sim }, get spawned() { return spawned },
    left: () => s.enemies.filter((e) => !e.dead).length,
  }
}
