"""Рендер всех кадров сайта.
python3 jobs.py <blender> <папка assets> <папка для PNG> [набор …]
assets: hi/*.glb, hdri/*.hdr, tex/*.jpg (см. README.md). Готовые PNG пропускаются, WebP кладутся в public/frames."""
import json, os, subprocess, sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FRAMES = os.path.join(HERE, '../../public/frames')
BL, A, OUT, *only = sys.argv[1:]
J = {}
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def job(name, model, env, size, frames, q=72, samples=48, **k):
    J[name] = (dict(model=model, env=env, size=size, frames=frames, font=FONT, assets=A, out=f'{OUT}/{name}', skip=True, samples=samples, **k), q)


def spin(n, **k): return [{**k, 'az': i * 360 / n} for i in range(n)]


# Первый экран: полный оборот
# 480 кадров идут в видео (автовращение), каждый пятый — ещё и в WebP (вращение рукой)
NARROW = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'
job('hero', 'at-400', 'studio', [1600, 760], spin(480, el=3.5, w=12.4, h=5.4, t=[0, 1.5, 0], angle=7), 78,
    real=1, font_narrow=NARROW, hdri='goegap', env_strength=.42, sun=2400, rim=1500, exposure=.35)
PICK = {'hero': 5}

# Услуги: пять поз, между ними по 30 кадров; номер кадра на сайте = положение прокрутки
base = dict(angle=0, ext=0, drop=2.2, load=0, clay=0, explode=0, roll=0, el=6, y=1.4)
STEPS = [
    {**base, 'angle': 47, 'ext': 8, 'drop': 9, 'load': 1, 'az': 14, 'el': 5, 'w': 19, 'h': 12, 'y': 4.7, 'shift': .19},
    {**base, 'az': 52, 'el': 8, 'w': 14, 'h': 6, 'roll': 9, 'shift': .17},
    {**base, 'angle': 58, 'ext': 3, 'drop': 5, 'roll': 9, 'az': 24, 'el': 4, 'w': 17, 'h': 11.4, 'y': 4.4, 'shift': .18},
    {**base, 'angle': 4, 'clay': 1, 'roll': 9, 'az': 142, 'el': 12, 'w': 15.5, 'h': 6, 'shift': -.2},
    {**base, 'clay': 1, 'explode': 1, 'roll': 9, 'az': 150, 'el': 22, 'w': 19, 'h': 8, 'y': 1.9, 'shift': -.19},
]
def at(p): return {**p, 't': [0, p['y'], 0]}
stage = []
for a, b in zip(STEPS, STEPS[1:]):
    stage += [at({k: a[k] + (b[k] - a[k]) * i / 30 for k in a}) for i in range(30)]
job('stage', 'at-400', 'studio', [1600, 900], stage + [at(STEPS[-1])], 72)
job('service', 'at-400', 'studio', [900, 900], [at({**s, 'shift': .02, 'w': s['w'] * .74, 'h': s['h'] * .9}) for s in STEPS], 78)

# Ролик секции «Услуги» (прокручивается скроллом): широкий для компьютера, квадратный для телефона
from services_story import story
for name, kind, size in (('services', 'wide', [1600, 900]), ('services-tall', 'tall', [900, 900])):
    job(name, 'at-400', 'studio', size, story(kind), samples=20, real=1, services=1, font_narrow=NARROW, brand_size=1.0, brand_y=5.72,
        hdri='goegap', env_strength=.42, sun=2400, rim=1500, exposure=.35)

# Проекты и подвал
job('project', 'at-400', 'yard', [1200, 1040], [dict(az=20, el=2.5, w=15.5, h=12.8, t=[-1.2, 5, 0], angle=47, ext=10, drop=10, load=1)], 80, hdri='construction_yard', env_rot=30, exposure=.7)
job('project2', 'at-160', 'yard', [1200, 1040], [dict(az=32, el=2.5, w=13.5, h=12, t=[0, 5, 0])], 80, hdri='construction_yard', env_rot=190, exposure=.7)
job('drive', 'at-400', 'studio', [1100, 270], [dict(az=0, el=3, w=10.8, h=2.6, t=[0, 1.12, 0], roll=i * .6283 / 8) for i in range(8)], 78)

# Карусель: полный оборот на реальной площадке
for m, rot, cam in (
    ('ltm-1060', 70, dict(el=3, w=13, h=10.4, t=[-.6, 4.1, 0])),
    ('rt-30', 0, dict(el=3.5, w=11.6, h=8.4, t=[0, 2.5, 0])),
    ('rt-40', 285, dict(el=3.5, w=12.4, h=9, t=[0, 2.5, 0])),
    ('at-160', 140, dict(el=3, w=12.6, h=11.4, t=[0, 4.8, 0])),
    ('at-400', 110, dict(el=4, w=11.6, h=8, t=[0, 2.2, 0], angle=12)),
):
    job(m, m, 'yard', [960, 750], spin(72, **cam), 64, env_rot=rot, exposure=.7)


def develop(src, yard=False):
    im = np.asarray(Image.open(src).convert('RGBA')).astype(np.float32) / 255
    if yard:  # проявка: светлее средние тона, света не выбиваем
        c = im[..., :3]
        c = 1 - (1 - c) ** 1.45
        im = np.clip(c + (c - .5) * .08, 0, 1)
    else:  # тень на полу плавно сходит на нет к краям кадра, сам кран не трогаем
        h, w = im.shape[:2]
        ramp = lambda n, m: np.clip(np.minimum(np.arange(n), np.arange(n)[::-1]) / m, 0, 1)
        k = np.minimum(ramp(w, w * .14)[None], ramp(h, h * .14)[:, None])
        k = k * k * (3 - 2 * k)
        im = im.copy()
        im[..., 3] *= np.where(im[..., :3].max(-1) < .012, k, 1)
    return im


def pack(a):
    src, dst, q, yard = a
    Image.fromarray((develop(src, yard) * 255 + .5).astype(np.uint8)).save(dst, quality=q, method=5)


def stacked(src):  # сверху цвет, умноженный на прозрачность, снизу маска: прозрачное видео для любого браузера
    im = develop(src)
    return (np.concatenate([im[..., :3] * im[..., 3:], np.repeat(im[..., 3:], 3, -1)]) * 255 + .5).astype(np.uint8).tobytes()


BG = np.array([0x46, 0x1e, 0x15], np.float32) / 255  # --color-brown, фон секции
def flat(src):
    im = develop(src); a = im[..., 3:]
    return ((im[..., :3] * a + BG * (1 - a)) * 255 + .5).astype(np.uint8)


def scrub(src, dst, size, crf):
    """Ролик для перемотки скроллом: без B-кадров и с частыми опорными, чтобы любой кадр открывался сразу"""
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{size[0]}x{size[1]}', '-r', '30', '-i', '-',
        '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'veryslow', '-crf', str(crf), '-g', '6', '-bf', '0', '-pix_fmt', 'yuv420p',
        '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', dst], stdin=subprocess.PIPE)
    with ProcessPoolExecutor(6) as ex:
        for i in range(0, len(src), 24):
            for b in ex.map(flat, src[i:i + 24]): ff.stdin.write(b.tobytes())
    ff.stdin.close()
    if ff.wait(): raise SystemExit('ffmpeg не собрал видео')
    Image.fromarray(flat(src[0])).save(dst.replace('.mp4', '.webp'), quality=80, method=6)
    print(os.path.basename(dst), os.path.getsize(dst) // 1024, 'КБ', flush=True)


def video(src, dst, size):
    w, h = size
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h * 2}', '-r', '24', '-i', '-',
        '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'slow', '-crf', '23', '-g', '24', '-pix_fmt', 'yuv420p',
        '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', dst], stdin=subprocess.PIPE)
    with ProcessPoolExecutor(6) as ex:
        for i in range(0, len(src), 24):
            for b in ex.map(stacked, src[i:i + 24]): ff.stdin.write(b)
    ff.stdin.close()
    if ff.wait(): raise SystemExit('ffmpeg не собрал видео')
    print(os.path.basename(dst), os.path.getsize(dst) // 1024, 'КБ', flush=True)


for name, (cfg, q) in J.items():
    if only and name not in only: continue
    os.makedirs(cfg['out'], exist_ok=True)
    f = f'{OUT}/{name}.json'
    json.dump(cfg, open(f, 'w'))
    ready = all(os.path.exists(f"{cfg['out']}/{i:03d}.png") for i in range(len(cfg['frames'])))
    if not ready: # всё посчитано — только упаковываем
      with open(f'{OUT}/{name}.log', 'w') as log:
          subprocess.run([BL, '-b', '-P', f'{HERE}/scene.py', '--', f], stdout=log, stderr=log, check=True)
    if name.startswith('services'):
        d = os.path.join(HERE, '../../public/video'); os.makedirs(d, exist_ok=True)
        scrub([f"{cfg['out']}/{i:03d}.png" for i in range(len(cfg['frames']))], f'{d}/{name}.mp4', cfg['size'], 25)
        continue
    dst = f'{FRAMES}/{name}'
    os.makedirs(dst, exist_ok=True)
    step = PICK.get(name, 1)
    src = [f"{cfg['out']}/{i:03d}.png" for i in range(len(cfg['frames']))]
    if step > 1: video(src, f'{dst}/spin.mp4', cfg['size'])
    src = src[::step]
    out = [f'{dst}/{i:03d}.webp' for i in range(len(src))]
    with ProcessPoolExecutor(6) as ex:
        list(ex.map(pack, [(a, b, q, cfg['env'] == 'yard') for a, b in zip(src, out)]))
    print(name, len(out), sum(map(os.path.getsize, out)) // 1024, 'КБ', flush=True)
