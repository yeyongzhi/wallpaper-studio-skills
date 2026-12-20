"""Render wallpaper previews and a cropped note cover with Pillow."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageStat

TEMPLATES = Path(__file__).resolve().parents[1] / 'templates'
SIZES = {'portrait': (1242, 1660), 'portrait-small': (1080, 1440),
         'square': (1080, 1080), 'landscape': (1200, 900),
         'landscape-large': (1440, 1080), 'wide': (2560, 1440)}
OUTPUTS = ('锁屏预览效果图.png', '桌面预览效果图.png', '左右对比预览图.png', '笔记封面图.png')


def crop_image(image, size, focus=(0.5, 0.5)):
    return ImageOps.fit(image, size, method=Image.Resampling.LANCZOS, centering=focus)


def render_screen(wallpaper, template, adaptive=False):
    with Image.open(template) as source:
        overlay = source.convert('RGBA')
    base = crop_image(wallpaper, overlay.size).convert('RGBA')
    if adaptive:
        overlay = color_lock_overlay(base, overlay)
    return Image.alpha_composite(base, overlay).convert('RGB')


def color_lock_overlay(base, overlay):
    """Choose dark or light ink independently for each lock-screen region."""
    alpha = overlay.getchannel('A')
    result = Image.new('RGBA', overlay.size)
    regions = ((50, 25, 240, 100), (590, 25, 800, 100),
               (100, 150, 750, 450), (120, 1620, 200, 1730),
               (630, 1620, 745, 1730), (250, 1790, 600, 1846))
    for box in regions:
        mask = alpha.crop(box)
        # Sample the pixels directly behind the glyphs, using linear-light
        # relative luminance. This stays local when the wallpaper is uneven.
        pixels = base.crop(box).convert('RGB').getdata()
        values = []
        for (r, g, b), a in zip(pixels, mask.getdata()):
            if a >= 128:
                def linear(c):
                    c /= 255
                    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
                values.append(0.2126 * linear(r) + 0.7152 * linear(g) + 0.0722 * linear(b))
        if not values:
            continue
        luminance = sum(values) / len(values)
        ink = (20, 20, 24) if (luminance + 0.05) / 0.05 >= 1.05 / (luminance + 0.05) else (255, 255, 255)
        layer = Image.new('RGBA', mask.size, (*ink, 0))
        layer.putalpha(mask)
        result.alpha_composite(layer, box[:2])
    return result


def comparison(wallpaper, lock, home):
    canvas_size = (1800, 1600)
    sample = wallpaper.resize((64, 64), Image.Resampling.BOX)
    color = tuple(round(v) for v in ImageStat.Stat(sample).mean)
    canvas = Image.new('RGBA', canvas_size, (*color, 255))
    height = 1340
    screens = [im.resize((round(im.width * height / im.height), height),
                         Image.Resampling.LANCZOS).convert('RGBA') for im in (lock, home)]
    gap = 100
    x = (canvas.width - sum(im.width for im in screens) - gap) // 2
    y = (canvas.height - height) // 2
    for screen in screens:
        mask = Image.new('L', screen.size)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, screen.width - 1, height - 1), radius=55, fill=255)
        shadow = Image.new('L', canvas_size)
        shadow.paste(mask, (x, y + 12))
        shadow = shadow.filter(ImageFilter.GaussianBlur(22)).point(lambda a: int(a * 0.5))
        canvas = Image.alpha_composite(canvas, Image.merge('RGBA', (Image.new('L', canvas_size),) * 3 + (shadow,)))
        screen.putalpha(mask)
        canvas.alpha_composite(screen, (x, y))
        x += screen.width + gap
    return canvas.convert('RGB')


def main():
    parser = argparse.ArgumentParser(description='生成锁屏、桌面、并排预览和笔记封面')
    parser.add_argument('wallpaper', type=Path)
    parser.add_argument('--output-dir', type=Path)
    parser.add_argument('--cover', choices=SIZES, default='portrait')
    parser.add_argument('--focus', default='0.5,0.5', help='封面裁剪中心，两个 0 到 1 的数')
    args = parser.parse_args()
    try:
        focus = tuple(float(v) for v in args.focus.split(','))
        if len(focus) != 2 or not all(0 <= v <= 1 for v in focus):
            raise ValueError
    except ValueError:
        parser.error('--focus 必须为两个 0 到 1 的数，例如 0.6,0.4')
    output = args.output_dir or args.wallpaper.with_name(args.wallpaper.stem + '-预览')
    if any((output / name).exists() for name in OUTPUTS):
        parser.error('输出文件已存在，请指定新的 --output-dir')
    with Image.open(args.wallpaper) as source:
        image = ImageOps.exif_transpose(source).convert('RGB')
    home = render_screen(image, TEMPLATES / '01-主屏幕透明模板.png')
    lock = render_screen(image, TEMPLATES / '02-锁屏透明模板.png', adaptive=True)
    results = (lock, home, comparison(image, lock, home), crop_image(image, SIZES[args.cover], focus))
    output.mkdir(parents=True, exist_ok=True)
    for name, result in zip(OUTPUTS, results):
        result.save(output / name, 'PNG')
        print(output / name)


if __name__ == '__main__':
    main()
