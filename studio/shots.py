"""Turns the captures in studio/out into the site's pictures.

studio/out/*.png       double-size app captures from capture.mjs. app and shot captures become .webp files of the same name;
                       the now-* captures become the homepage's crop-* pictures: part of the window at its real size.
studio/out/castle/*.png  2560x1440 frames taken in Minecraft (Tectonic, Distant Horizons + SeedGen, Iris with Photon). They become the homepage's world-* pictures.
AVIF first, plus a WebP for older browsers.
"""
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parent.parent
out = root / 'studio/out'
CROPS = {'setup': (332, 132, 1128, 722), 'watch': (236, 56, 960, 599)}
WINDOW = (0, 0, 1180, 640)  # the whole app, for the download page
# name: (frame, crop box, widths)
GAME = {
    'world-day': ('f_hero6001500', None, (2560, 1280)), 'world-night': ('f_night128001500', None, (2560, 1280)),
    'world-sunset': ('f_dawn126501500', (0, 0, 2560, 1300), (2560, 1280)), 'world-valley': ('f_pan7001500', (0, 80, 2560, 1360), (1920, 1280)),
    'world-plain': ('f_vista900p', (320, 0, 2180, 1440), (1488,)), 'world-far': ('f_vista900m', (320, 0, 2180, 1440), (1488,)),
    'world-join': ('j_typed', (350, 0, 2210, 1440), (1488,)), 'world-join-empty': ('j_typed', (350, 0, 2210, 1440), (1488,)),
    'world-intact': ('f_blast1700ok', (330, 0, 2190, 1440), (1488,)), 'world-wrecked': ('f_blast1700bad', (330, 0, 2190, 1440), (1488,)),
}
JOIN_TEXT = (690, 712, 1866, 800)  # inside Minecraft's black text box: the same screen before anything is typed


def app():
    for png in sorted(out.glob('*.png')):
        if png.stem.startswith('now-'):
            continue
        image = Image.open(png).convert('RGB')
        image = image.resize((image.width // 2, image.height // 2), Image.LANCZOS)
        image.save(root / f'{png.stem}.webp', quality=88, method=6)
        print(png.stem, image.size, (root / f'{png.stem}.webp').stat().st_size)


def home():
    for name, box in CROPS.items():
        crop = Image.open(out / f'now-{name}.png').convert('RGB').crop([v * 2 for v in box])
        crop.save(root / f'crop-{name}.avif', quality=66, speed=2)
        crop.resize((crop.width // 2, crop.height // 2), Image.LANCZOS).save(root / f'crop-{name}.webp', quality=86, method=6)
        print('crop-' + name, crop.size, (root / f'crop-{name}.avif').stat().st_size)
    Image.open(out / 'now-run.png').convert('RGB').crop([v * 2 for v in WINDOW]).resize((1770, 960), Image.LANCZOS).save(root / 'app-overview.webp', quality=88, method=6)
    for name, (frame, box, widths) in GAME.items():
        image = Image.open(out / f'castle/{frame}.png').convert('RGB')
        if name == 'world-join-empty':
            image.paste((0, 0, 0), JOIN_TEXT)
        image = image.crop(box) if box else image
        for n, width in enumerate(widths):
            small = image.resize((width, round(image.height * width / image.width)), Image.LANCZOS)
            file = root / (name + ('-s' if n else ''))
            small.save(f'{file}.avif', quality=54 if width > 2000 else 62, speed=2)
            small.save(f'{file}.webp', quality=80, method=6)
            print(file.name, small.size, Path(f'{file}.avif').stat().st_size, Path(f'{file}.webp').stat().st_size)


if __name__ == '__main__':
    import sys
    if 'home' not in sys.argv:
        app()
    home()
