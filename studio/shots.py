"""Turns the captures in studio/out into the site's pictures.

studio/out/*.png       double-size app captures from capture.mjs. app and shot captures become .webp files of the same name;
                       the now-* captures become the homepage's crop-* pictures: part of the window at its real size.
studio/out/game/*.png  2560x1440 frames taken in Minecraft (shader pack: Photon). They become the homepage's world-* pictures.
AVIF first, plus a WebP for older browsers.
"""
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parent.parent
out = root / 'studio/out'
CROPS = {'setup': (332, 132, 1128, 722), 'run': (236, 44, 1166, 741)}
# name: (frame, crop box, widths)
GAME = {
    'world-dusk': ('k_pier', None, (2560, 1280)), 'world-night': ('k_night2', None, (2560, 1280)), 'world-dawn': ('k_dawn1', (0, 60, 2560, 1360), (2560, 1280)),
    'world-plain': ('k_wide_plain', (640, 0, 2500, 1440), (1488,)), 'world-shaders': ('k_wide_mods', (640, 0, 2500, 1440), (1488,)),
    'world-join': ('k_join1', (350, 0, 2210, 1440), (1488,)), 'world-join-empty': ('h_join', (350, 0, 2210, 1440), (1488,)),
    'world-intact': ('b_ok_c', (190, 0, 2050, 1440), (1488,)), 'world-wrecked': ('b_bad_c', (190, 0, 2050, 1440), (1488,)),
}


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
    for name, (frame, box, widths) in GAME.items():
        image = Image.open(out / f'game/{frame}.png').convert('RGB')
        image = image.crop(box) if box else image
        for n, width in enumerate(widths):
            small = image.resize((width, round(image.height * width / image.width)), Image.LANCZOS)
            file = root / (name + ('-s' if n else ''))
            small.save(f'{file}.avif', quality=62, speed=2)
            small.save(f'{file}.webp', quality=80, method=6)
            print(file.name, small.size, Path(f'{file}.avif').stat().st_size, Path(f'{file}.webp').stat().st_size)


if __name__ == '__main__':
    import sys
    if 'home' not in sys.argv:
        app()
    home()
