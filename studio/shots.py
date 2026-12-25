"""Shrinks studio/out/*.png (double-size captures from capture.mjs) to the site's .webp screenshots."""
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parent.parent
for png in sorted((root / 'studio/out').glob('*.png')):
    image = Image.open(png).convert('RGB')
    image = image.resize((image.width // 2, image.height // 2), Image.LANCZOS)
    image.save(root / f'{png.stem}.webp', quality=88, method=6)
    print(png.stem, image.size, (root / f'{png.stem}.webp').stat().st_size)
