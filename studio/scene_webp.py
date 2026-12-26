"""Turns the render from scene.py into the site's hero pictures: python studio/scene_webp.py RENDER.png (2400x1000)."""
import sys
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parent.parent
image = Image.open(sys.argv[1]).convert('RGB')
assert image.size == (2400, 1000), image.size
image.save(root / 'hero-scene.webp', quality=80, method=6)
# Phones show only the two houses and the dock.
image.crop((1070, 0, 2400, 1000)).resize((1064, 800), Image.LANCZOS).save(root / 'hero-scene-small.webp', quality=78, method=6)
for name in ('hero-scene.webp', 'hero-scene-small.webp'):
    print(name, (root / name).stat().st_size)
