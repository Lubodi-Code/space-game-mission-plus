"""Monta el short: textos, tier list y audio sobre las tomas de grabar.py.
Uso: montar.py            → todo (segmentos en paralelo + audio + short_torretas.mp4)
     montar.py seg <id>   → un solo segmento"""
import sys, json, subprocess, pathlib, functools, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe()
AQUI = pathlib.Path(__file__).parent; T = AQUI / 'tomas'; SEG = T / 'seg'; SEG.mkdir(parents=True, exist_ok=True)
SND = AQUI.parents[2] / 'game' / 'sounds'
W, H, FPS = 1080, 1920, 60
ORDEN = ['laser', 'missile', 'cryo', 'mortar', 'railgun', 'tesla', 'flak']
NOMBRE = {'laser': 'LÁSER', 'missile': 'MISILES', 'cryo': 'CRIOGÉNICA', 'mortar': 'MORTERO', 'railgun': 'CAÑÓN DE RIEL', 'tesla': 'BOBINA TESLA', 'flak': 'FLAK'}
D = {k: json.loads((T / f'r_{k}.json').read_text(encoding='utf-8')) for k in ORDEN}
RANK = sorted(ORDEN, key=lambda k: -D[k]['bajas'])
GANA = RANK[0]
FIN = json.loads((T / f'final_{GANA}.json').read_text(encoding='utf-8'))
HOOK = int(2.4 * FPS); TIER = int(7.4 * FPS)

@functools.lru_cache(None)
def fuente(t): return ImageFont.truetype('C:/Windows/Fonts/ariblk.ttf', t)
def rgb(css): return tuple(int(css[i:i + 2], 16) for i in (1, 3, 5))

@functools.lru_cache(4000)
def texto(s, tam, color, borde=None):
    """Texto con borde negro y sombra, como imagen recortada. Se achica si no cabe."""
    while fuente(tam).getlength(s) > W - 150: tam -= 4
    f = fuente(tam); b = borde or max(4, tam // 11)
    x0, y0, x1, y1 = f.getbbox(s, stroke_width=b)
    im = Image.new('RGBA', (x1 - x0 + 24, y1 - y0 + 24))
    d = ImageDraw.Draw(im)
    d.text((12 - x0, 18 - y0), s, font=f, fill=(0, 0, 0, 150), stroke_width=b, stroke_fill=(0, 0, 0, 150))
    d.text((12 - x0, 10 - y0), s, font=f, fill=color, stroke_width=b, stroke_fill=(5, 6, 16, 255))
    return im
@functools.lru_cache(None)
def retrato(k, t):
    im = Image.open(T / f'retrato_{k}.png'); im = im.crop(im.getbbox()); im.thumbnail((t, t), Image.LANCZOS)
    g = Image.new('RGBA', (im.width + 80, im.height + 80)); g.paste(im, (40, 40))
    halo = Image.new('RGBA', g.size, rgb(D[k]['color']) + (0,)); halo.putalpha(g.getchannel('A').filter(ImageFilter.GaussianBlur(20)).point(lambda v: int(v * .7)))
    return Image.alpha_composite(halo, g)
def poner(fr, im, cx, cy, esc=1.0, alfa=1.0):
    if esc <= 0.02 or alfa <= 0: return
    if abs(esc - 1) > .004: im = im.resize((max(1, int(im.width * esc)), max(1, int(im.height * esc))), Image.BILINEAR)
    m = im.getchannel('A')
    if alfa < 1: m = m.point(lambda v: int(v * alfa))
    fr.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)), m)
def rebote(t, d=.28):
    """0→1 con un pequeño rebote (entrada de textos)."""
    if t <= 0: return 0
    if t >= d: return 1
    x = t / d - 1; return 1 + 2.7 * x ** 3 + 1.7 * x ** 2
def oscurecer(fr, y0, y1, a):
    c = fr.crop((0, y0, W, y1)); fr.paste(Image.blend(c, Image.new('RGB', c.size, (4, 5, 14)), a), (0, y0))

def leer(archivo, desde=0, n=None):
    p = subprocess.Popen([FF, '-loglevel', 'error', '-i', str(archivo), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    i = 0
    while n is None or i < desde + n:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        if i >= desde: yield Image.frombytes('RGB', (W, H), b)
        i += 1
    p.kill()
def escribir(sid, cuadros):
    p = subprocess.Popen([FF, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
        '-c:v', 'libx264', '-preset', 'fast', '-crf', '17', '-pix_fmt', 'yuv420p', '-threads', '3', str(SEG / f'{sid}.mp4')], stdin=subprocess.PIPE)
    n = 0
    for f in cuadros: p.stdin.write(f.tobytes()); n += 1
    p.stdin.close(); p.wait(); print(sid, n, flush=True)

def gancho():
    for i, fr in enumerate(leer(T / f'final_{GANA}.mp4', 200, HOOK)):
        t = i / FPS
        z = 1.12 - .12 * min(1, t / 2.4)
        w, h = int(W / z), int(H / z); fr = fr.crop(((W - w) // 2, int((H - h) * .7), (W - w) // 2 + w, int((H - h) * .7) + h)).resize((W, H), Image.BILINEAR)
        oscurecer(fr, 250, 800, .45)
        poner(fr, texto('¿QUÉ TORRETA', 112, '#ffffff'), W / 2, 380, rebote(t + .2))
        poner(fr, texto('AGUANTA MÁS?', 112, '#ffd24a'), W / 2, 515, rebote(t + .05))
        poner(fr, texto('10 iguales contra la misma horda', 48, '#8be9fd'), W / 2, 660, rebote(t - .45))
        yield fr

def ronda(k):
    d = D[k]; i0 = ORDEN.index(k); c = d['color']; cu = d['cuadros']
    previo = max([D[q]['bajas'] for q in ORDEN[:i0]], default=-1)
    fin = next((j for j, q in enumerate(cu) if q[1] == 0), len(cu) - 54)
    ult = 0; golpe = -99
    for i, fr in enumerate(leer(T / f'r_{k}.mp4')):
        if i >= len(cu): break
        t = i / FPS; bajas, vivas, _ = cu[i]
        if bajas > ult: golpe = i; ult = bajas
        oscurecer(fr, 190, 560, .5)
        # Entrada: retrato grande y nombre; luego sube al encabezado.
        e = min(1, max(0, (t - .75) / .3)); e = e * e * (3 - 2 * e)
        if e < 1:
            poner(fr, retrato(k, 460), W / 2 + (170 - W / 2) * e, 800 + (380 - 800) * e, rebote(t + .06) * (1 - .62 * e))
            if e == 0: poner(fr, texto(NOMBRE[k], 120, c), W / 2, 1130, rebote(t))
        else: poner(fr, retrato(k, 175), 170, 380)
        poner(fr, texto(f'RONDA {i0 + 1} DE 7', 40, '#c9d6ff'), 640, 248)
        if e > 0: poner(fr, texto(NOMBRE[k], 74 if len(NOMBRE[k]) < 11 else 62, c), 640, 325, 1, e)
        pop = 1 + .16 * max(0, 1 - (i - golpe) / 7)
        poner(fr, texto(str(bajas), 118, '#ffffff'), 640, 435, pop)
        poner(fr, texto('NAVES DESTRUIDAS', 34, '#c9d6ff'), 640, 522)
        # Torretas en pie
        for q in range(10):
            x = 270 + q * 60; on = q < vivas
            ImageDraw.Draw(fr).rounded_rectangle((x, 1478, x + 46, 1502), 8, fill=rgb(c) if on else (45, 48, 66), outline=(5, 6, 16), width=3)
        poner(fr, texto(f'{vivas} DE 10 EN PIE', 38, '#ffffff'), W / 2, 1545)
        if i >= fin:
            q = (i - fin) / FPS
            oscurecer(fr, 780, 1180, .55 * min(1, q / .12))
            record = bajas > previo
            poner(fr, texto('¡NUEVO RÉCORD!' if record and i0 else 'LÍNEA DESTRUIDA', 92, '#ffd24a' if record and i0 else '#ff5566'), W / 2, 900, rebote(q, .22))
            poner(fr, texto(f'{bajas} naves' if bajas != 1 else '1 nave', 104, '#ffffff'), W / 2, 1050, rebote(q - .1, .22))
        yield fr

def final():
    cu = FIN['cuadros']; c = FIN['color']; golpe = -99; ult = 0
    fin = next((j for j, q in enumerate(cu) if q[1] == 0), len(cu) - 54)
    for i, fr in enumerate(leer(T / f'final_{GANA}.mp4')):
        if i >= len(cu): break
        t = i / FPS; bajas, vivas, _ = cu[i]
        if bajas > ult: golpe = i; ult = bajas
        oscurecer(fr, 190, 560, .5)
        poner(fr, texto(f'{NOMBRE[GANA]} CONTRA', 64, c), W / 2, 262)
        poner(fr, texto('1000 NAVES', 116, '#ffffff'), W / 2, 365, rebote(t + .05))
        poner(fr, texto(f'{bajas} / 1000', 78, '#ffd24a'), W / 2, 492, 1 + .14 * max(0, 1 - (i - golpe) / 7))
        for q in range(10):
            x = 270 + q * 60
            ImageDraw.Draw(fr).rounded_rectangle((x, 1478, x + 46, 1502), 8, fill=rgb(c) if q < vivas else (45, 48, 66), outline=(5, 6, 16), width=3)
        if i >= fin:
            q = (i - fin) / FPS
            oscurecer(fr, 780, 1180, .55 * min(1, q / .12))
            gano = vivas > 0
            poner(fr, texto('¡SOBREVIVIÓ!' if gano else 'NI LA MEJOR PUDO', 96, '#49e07a' if gano else '#ff5566'), W / 2, 900, rebote(q, .22))
            poner(fr, texto(f'{bajas} de 1000', 104, '#ffffff'), W / 2, 1050, rebote(q - .1, .22))
        yield fr

CORTO = {'laser': 'LÁSER', 'missile': 'MISILES', 'cryo': 'HIELO', 'mortar': 'MORTERO', 'railgun': 'RIEL', 'tesla': 'TESLA', 'flak': 'FLAK'}
NIVEL = {'S': '#ff6b7a', 'A': '#ffb454', 'B': '#ffe066', 'C': '#7fe08a', 'D': '#7fb8ff'}
def nivel(k):
    """Por bajas respecto a la mejor."""
    p = D[k]['bajas'] / D[GANA]['bajas']
    return 'S' if p >= .9 else 'A' if p >= .7 else 'B' if p >= .42 else 'C' if p >= .2 else 'D'
def tier():
    base = next(leer(T / f'final_{GANA}.mp4', 60, 1)).filter(ImageFilter.GaussianBlur(14))
    base = Image.blend(base, Image.new('RGB', base.size, (6, 8, 22)), .62)
    alto, y0 = 190, 400
    for j, (n, c) in enumerate(NIVEL.items()):
        y = y0 + j * (alto + 14); d = ImageDraw.Draw(base)
        d.rounded_rectangle((60, y, W - 60, y + alto), 22, fill=(17, 21, 42)); d.rounded_rectangle((60, y, 220, y + alto), 22, fill=rgb(c))
        f = fuente(110); d.text((140, y + alto / 2), n, font=f, fill=(10, 12, 26), anchor='mm')
    salida = list(reversed(RANK))
    usados = {}
    pos = {}
    for k in RANK:
        n = nivel(k); q = usados.get(n, 0); usados[n] = q + 1
        pos[k] = (350 + q * 260, y0 + list(NIVEL).index(n) * (alto + 14) + alto / 2)
    for i in range(TIER):
        t = i / FPS; fr = base.copy()
        poner(fr, texto('TIER LIST', 124, '#ffd24a'), W / 2, 285, rebote(t + .1))
        for j, k in enumerate(salida):
            q = t - .3 - j * .36; x, y = pos[k]
            if q <= 0: continue
            poner(fr, retrato(k, 124), x, y - 20, 1 + 1.3 * max(0, 1 - q / .2), min(1, q / .1))
            poner(fr, texto(f"{CORTO[k]} {D[k]['bajas']}", 32, '#ffffff'), x, y + 66, 1, min(1, q / .1))
        q = t - 3.2
        poner(fr, texto('¿Cuál usarías vos?', 72, '#ffffff'), W / 2, 1482, rebote(q))
        poner(fr, texto('Jugalo en tu navegador:', 44, '#ffffff'), W / 2, 1562, rebote(q - .25))
        poner(fr, texto('space-game-mission-plus.vercel.app', 44, '#8be9fd'), W / 2, 1628, rebote(q - .4))
        yield fr

SEGS = ['00_gancho'] + [f'{i + 1:02d}_{k}' for i, k in enumerate(ORDEN)] + ['08_final', '09_tier']
def hacer(sid):
    n = sid.split('_')[1]
    escribir(sid, gancho() if n == 'gancho' else final() if n == 'final' else tier() if n == 'tier' else ronda(n))

# ------------------------------------------------------------------ audio (sonidos propios del juego y Kenney CC0)
SR = 44100
@functools.lru_cache(None)
def son(ruta, vel=1.0):
    r = subprocess.run([FF, '-loglevel', 'error', '-i', str(SND / ruta), '-f', 'f32le', '-ac', '2', '-ar', str(int(SR / vel)), '-'], capture_output=True).stdout
    return np.frombuffer(r, np.float32).reshape(-1, 2)
def banco(b): return sorted(str(p.relative_to(SND)) for p in (SND / b).glob('*.ogg'))
TIRO = {'laser': ('kenney/laser', .34, 1), 'missile': ('kenney/thruster', .5, 1), 'cryo': ('kenney/phaser', .26, 1), 'mortar': ('gen/mortarLaunch', .7, 1),
        'railgun': ('gen/laserHeavy', .5, 1), 'tesla': ('kenney/zap', .34, 1), 'flak': ('kenney/hitHeavy', .3, 1.3)}
OTROS = {'baja': ('kenney/boom', .2, 1.5, 60), 'bajaG': ('gen/mortarImpact', .75, .9, 120), 'cae': ('gen/mortarImpact', .95, .8, 40), 'rayoE': ('gen/enemyShot', .13, 1, 75), 'misilE': ('kenney/thruster', .14, 1.3, 90)}
def audio(durs):
    total = sum(durs); L = int(total / FPS * SR) + SR; fx = np.zeros((L, 2), np.float32); mus = np.zeros((L, 2), np.float32)
    az = random.Random(4)
    def mete(dst, s, t, g, pan=0.0, maxd=None):
        a = int(t * SR); s = s[:int(maxd * SR)] if maxd else s; s = s[:max(0, L - a)]
        dst[a:a + len(s)] += s * np.array([g * (1 - max(0, pan)), g * (1 + min(0, pan))], np.float32)
    def eventos(d, key, t0, desde=0, n=None):
        ult = {}
        for ms, k in d['eventos']:
            q = ms / 1000 / d['pasos'] - desde / FPS
            if q < 0 or (n and q > n / FPS): continue
            b, g, v, gap = (*TIRO[key], 55) if k == 'tiro' else OTROS[k]
            if q - ult.get(k, -9) < gap / 1000: continue
            ult[k] = q; mete(fx, son(az.choice(banco(b)), v), t0 + q, g * az.uniform(.8, 1.1), az.uniform(-.4, .4), 1.6)
    ini = np.cumsum([0] + durs) / FPS
    eventos(FIN, GANA, 0, 200, HOOK)
    mejor = -1
    for i, k in enumerate(ORDEN):
        t0 = ini[i + 1]; eventos(D[k], k, t0)
        mete(fx, son(banco('kenney/warp')[0]), t0 - .12, .35, 0, 1.2)
        fin = next((j for j, q in enumerate(D[k]['cuadros']) if q[1] == 0), 0) / FPS
        rec = D[k]['bajas'] > mejor and i > 0; mejor = max(mejor, D[k]['bajas'])
        mete(fx, son(banco('kenney/jingleLevel' if rec else 'kenney/jingleLose')[0]), t0 + fin, .5)
    eventos(FIN, GANA, ini[8]); mete(fx, son(banco('kenney/warp')[0]), ini[8] - .12, .4, 0, 1.2)
    for j in range(7): mete(fx, son(banco('kenney/uiConfirm')[0], 1 + .06 * j), ini[9] + .3 + j * .36, .6)
    def pista(f, a, b, g):
        s = son(f); n = int((b - a) * SR); s = np.tile(s, (n // len(s) + 1, 1))[:n].copy(); r = min(n // 4, int(.25 * SR)); e = np.linspace(0, 1, r)[:, None]
        s[:r] *= e; s[-r:] *= e[::-1]; mete(mus, s, a, g / (np.sqrt((s ** 2).mean()) + 1e-6))
    pista('gen/music/combatPulse.ogg', 0, ini[8] + .1, .10)
    pista('gen/music/bossSiege.ogg', ini[8] - .1, ini[9] + .1, .12)
    pista('gen/music/victoryTheme.ogg', ini[9] - .05, total / FPS, .11)
    m = np.tanh(1.15 * (fx + mus))[:int(total / FPS * SR)]
    m[-SR // 2:] *= np.linspace(1, 0, SR // 2)[:, None]
    (SEG / 'audio.f32').write_bytes(m.astype(np.float32).tobytes())

def cuadros_de(sid):
    r = subprocess.run([FF, '-i', str(SEG / f'{sid}.mp4'), '-map', '0:v', '-c', 'copy', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return int(r.split('frame=')[-1].split()[0])
def unir():
    durs = [cuadros_de(s) for s in SEGS]; audio(durs)
    (SEG / 'lista.txt').write_text(''.join(f"file '{s}.mp4'\n" for s in SEGS))
    out = AQUI / 'short_torretas.mp4'
    subprocess.run([FF, '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(SEG / 'lista.txt'), '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', str(SEG / 'audio.f32'),
        '-c:v', 'libx264', '-preset', 'medium', '-crf', '22', '-maxrate', '12M', '-bufsize', '24M', '-pix_fmt', 'yuv420p', '-af', 'loudnorm=I=-14:TP=-1.2:LRA=9', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', str(out)], check=True)
    print(out, round(sum(durs) / FPS, 1), 's', [(k, D[k]['bajas'], nivel(k)) for k in RANK], flush=True)

if __name__ == '__main__':
    if sys.argv[1:2] == ['seg']: hacer(sys.argv[2])
    elif sys.argv[1:2] == ['unir']: unir()
    else:
        cola = list(SEGS); vivos = []
        while cola or vivos:
            while cola and len(vivos) < 4: vivos.append(subprocess.Popen([sys.executable, __file__, 'seg', cola.pop(0)]))
            vivos = [p for p in vivos if p.poll() is None]; __import__('time').sleep(.2)
        unir()
