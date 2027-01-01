"""Render wallpaper previews and a cropped note cover with Pillow."""
import argparse
import colorsys
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageStat

TEMPLATES = Path(__file__).resolve().parents[1] / 'templates'


def default_phone_frame(templates=TEMPLATES):
    """Find the local iPhone 17 Pro silver portrait bezel."""
    legacy = templates / 'phone-frames/iphone-17-pro-silver.png'
    if legacy.is_file():
        return legacy
    products = templates / 'product-bezels'
    if products.is_dir():
        for candidate in sorted(products.rglob('*.png')):
            name = candidate.name.lower()
            if name in ('iphone 17 pro - silver - portrait.png',
                        'iphone-17-pro-silver.png'):
                return candidate
    return None
SIZES = {'portrait': (1242, 1660), 'portrait-small': (1080, 1440),
         'square': (1080, 1080), 'landscape': (1200, 900),
         'landscape-large': (1440, 1080), 'wide': (2560, 1440)}
PHONE_OUTPUT = '手机壁纸预览图.png'
EXTRA_OUTPUT = '平板电脑壁纸预览图.png'
COVER_OUTPUT = '笔记封面图.png'


def crop_image(image, size, focus=(0.5, 0.5)):
    return ImageOps.fit(image, size, method=Image.Resampling.LANCZOS, centering=focus)


def adaptive_ink(base, box):
    """Choose a tinted light or dark ink against the local wallpaper."""
    sample = base.crop(box).convert('RGB').resize((32, 32), Image.Resampling.BOX)
    rgb = tuple(v / 255 for v in ImageStat.Stat(sample).mean)
    hue, saturation, _ = colorsys.rgb_to_hsv(*rgb)

    def luminance(color):
        def linear(c):
            return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        r, g, b = map(linear, color)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    background = luminance(rgb)
    candidates = [colorsys.hsv_to_rgb(hue, max(0.08, min(saturation, 0.38)), value)
                  for value in (0.20, 0.96)]
    def contrast(color):
        light, dark = sorted((background, luminance(color)), reverse=True)
        return (light + 0.05) / (dark + 0.05)
    return tuple(round(c * 255) for c in max(candidates, key=contrast))


def clock_mask(size, base, font_path=None, stretch=None):
    """Use the iPhone template's bold clock glyphs unless a font is requested."""
    with Image.open(TEMPLATES / '02-锁屏透明模板.png') as template:
        reference = template.convert('RGBA').getchannel('A').crop((100, 235, 750, 455))
    reference = reference.crop(reference.getbbox())
    if font_path:
        try:
            font = ImageFont.truetype(font_path, 180)
        except OSError as exc:
            raise ValueError('无法打开指定字体') from exc
        bounds = font.getbbox('18:22')
        glyph = Image.new('L', (bounds[2] - bounds[0], bounds[3] - bounds[1]))
        ImageDraw.Draw(glyph).text((-bounds[0], -bounds[1]), '18:22', font=font, fill=255)
        scale = min(reference.width / glyph.width, reference.height / glyph.height)
        glyph = glyph.resize((round(glyph.width * scale), round(glyph.height * scale)),
                             Image.Resampling.LANCZOS)
    else:
        glyph = reference
    # Stretch vertically only. The reference template sets the maximum width.
    width = min(glyph.width, reference.width)
    height = round(glyph.height * (stretch if stretch is not None else 1))
    glyph = glyph.resize((width, height), Image.Resampling.LANCZOS)
    mask = Image.new('L', size)
    mask.paste(glyph, ((size[0] - width) // 2, 245))
    return mask


def date_mask(alpha):
    """Keep the template's localized date and enlarge it for clear hierarchy."""
    glyph = alpha.crop((100, 150, 750, 215))
    glyph = glyph.crop(glyph.getbbox())
    glyph = glyph.resize((round(glyph.width * 1.20), round(glyph.height * 1.20)),
                         Image.Resampling.LANCZOS)
    mask = Image.new('L', alpha.size)
    mask.paste(glyph, ((alpha.width - glyph.width) // 2, 145))
    return mask


def render_screen(wallpaper, template, screen='home', font_path=None, stretch=None, suppress_island=False):
    with Image.open(template) as source:
        overlay = source.convert('RGBA')
    if suppress_island:
        overlay.paste((0, 0, 0, 0), (300, 20, 550, 100))
    base = crop_image(wallpaper, overlay.size).convert('RGBA')
    overlay = color_overlay(base, overlay, screen, font_path, stretch)
    return Image.alpha_composite(base, overlay).convert('RGB')


def color_overlay(base, overlay, screen, font_path=None, stretch=None):
    """Adapt monochrome interface elements without tinting the app icons."""
    alpha = overlay.getchannel('A')
    result = overlay.copy() if screen == 'home' else Image.new('RGBA', overlay.size)
    if screen == 'home':
        regions = [((50, 25, 240, 100), 'mono'), ((590, 25, 800, 105), 'mono'),
                   ((60, 335, 795, 375), 'mono'), ((390, 1535, 460, 1575), 'mono'),
                   ((250, 1790, 600, 1846), 'mono')]
    else:
        regions = [((50, 25, 240, 100), 'mono'), ((590, 25, 800, 100), 'mono'),
                   ((250, 1790, 600, 1846), 'mono')]
        # Preserve the opaque Dynamic Island independently of the tinted status icons.
        result.alpha_composite(overlay.crop((300, 20, 550, 90)), (300, 20))
        # iPhone lock-screen controls are white symbols on translucent dark circles.
        draw = ImageDraw.Draw(result)
        for cx in (162, 688):
            draw.ellipse((cx - 52, 1624, cx + 52, 1728), fill=(25, 25, 25, 135))
        for box in ((130, 1625, 195, 1725), (635, 1625, 740, 1725)):
            mask = alpha.crop(box)
            layer = Image.new('RGBA', mask.size, (255, 255, 255, 0))
            layer.putalpha(mask)
            result.alpha_composite(layer, box[:2])
    for box, kind in regions:
        mask = alpha.crop(box)
        if mask.getbbox() is None:
            continue
        ink = adaptive_ink(base, box)
        layer = Image.new('RGBA', mask.size, (*ink, 0))
        layer.putalpha(mask)
        if screen == 'home':
            result.paste(layer, box[:2])
        else:
            result.alpha_composite(layer, box[:2])
    if screen == 'lock':
        date = date_mask(alpha)
        date_layer = Image.new('RGBA', overlay.size, (*adaptive_ink(base, date.getbbox()), 0))
        date_layer.putalpha(date)
        result.alpha_composite(date_layer)
        mask = clock_mask(overlay.size, base, font_path, stretch)
        ink = adaptive_ink(base, mask.getbbox())
        # A subtle shadow helps over detailed wallpaper.
        shadow = mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2)).point(lambda a: round(a * 0.55))
        edge = (235, 230, 220) if sum(ink) < 380 else (20, 18, 24)
        shade = Image.new('RGBA', overlay.size, (*edge, 0))
        shade.putalpha(shadow)
        result.alpha_composite(shade)
        layer = Image.new('RGBA', overlay.size, (*ink, 0))
        layer.putalpha(mask)
        result.alpha_composite(layer)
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


def presentation_background(wallpaper, size):
    """Use a softly blurred, subdued crop of the wallpaper behind the devices."""
    background = crop_image(wallpaper, size).filter(ImageFilter.GaussianBlur(55)).convert('RGB')
    tint = Image.new('RGB', size, (38, 35, 44))
    return Image.blend(background, tint, 0.30).convert('RGBA')


def place_device(canvas, screen, position, radius, rim=10):
    """Place a rounded display with a narrow frame and soft shadow."""
    x, y = position
    w, h = screen.size
    frame_size = (w + rim * 2, h + rim * 2)
    frame = Image.new('RGBA', frame_size)
    ImageDraw.Draw(frame).rounded_rectangle((0, 0, frame.width - 1, frame.height - 1),
                                            radius=radius + rim, fill=(32, 32, 36, 255))
    mask = Image.new('L', screen.size)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=radius, fill=255)
    frame.paste(screen.convert('RGBA'), (rim, rim), mask)
    shadow = Image.new('L', canvas.size)
    shadow.paste(frame.getchannel('A'), (x, y + 15))
    shadow = shadow.filter(ImageFilter.GaussianBlur(20)).point(lambda a: round(a * 0.55))
    shade = Image.new('RGBA', canvas.size, (12, 10, 18, 0))
    shade.putalpha(shadow)
    canvas.alpha_composite(shade)
    canvas.alpha_composite(frame, (x, y))


def place_phone(canvas, screen, position, radius, rim):
    """Draw a narrow black bezel with a fine metallic outer edge."""
    x, y = position
    w, h = screen.size
    size = (w + 2 * rim, h + 2 * rim)
    frame = Image.new('RGBA', size)
    draw = ImageDraw.Draw(frame)
    draw.rounded_rectangle((0, 0, size[0] - 1, size[1] - 1),
                           radius=radius + rim, fill=(112, 110, 108, 255))
    edge = max(1, rim // 3)
    draw.rounded_rectangle((edge, edge, size[0] - 1 - edge, size[1] - 1 - edge),
                           radius=radius + rim - edge, fill=(18, 18, 20, 255))
    mask = Image.new('L', screen.size)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=radius, fill=255)
    frame.paste(screen.convert('RGBA'), (rim, rim), mask)
    shadow = Image.new('L', canvas.size)
    shadow.paste(frame.getchannel('A'), (x, y + 10))
    shadow = shadow.filter(ImageFilter.GaussianBlur(16)).point(lambda a: round(a * 0.42))
    shade = Image.new('RGBA', canvas.size, (12, 10, 18, 0))
    shade.putalpha(shadow)
    canvas.alpha_composite(shade)
    canvas.alpha_composite(frame, (x, y))


def frame_phone_screen(screen, frame_path):
    """Composite a screen into the transparent opening of a device PNG."""
    with Image.open(frame_path) as source:
        frame = source.convert('RGBA')
    # Flood-fill transparent pixels from the screen center. The exterior is
    # disconnected from the display opening by the device frame.
    regions = frame.getchannel('A').point(lambda a: 255 if a < 20 else 0)
    center = (frame.width // 2, frame.height // 2)
    if regions.getpixel(center) != 255:
        raise ValueError('外框 PNG 中心必须是透明屏幕区域')
    ImageDraw.floodfill(regions, center, 128)
    opening = regions.point(lambda a: 255 if a == 128 else 0)
    bounds = opening.getbbox()
    if not bounds or bounds == (0, 0, frame.width, frame.height):
        raise ValueError('无法识别封闭的屏幕区域')
    left, top, right, bottom = bounds
    display = crop_image(screen, (right - left, bottom - top)).convert('RGBA')
    composite = Image.new('RGBA', frame.size)
    composite.paste(display, (left, top))
    composite.putalpha(opening)
    composite.alpha_composite(frame)
    return composite.crop(frame.getbbox())


def framed_phone_presentation(wallpaper, lock, home, layout, frame_path):
    # Reuse the aperture calculation for both screens.
    first = frame_phone_screen(lock, frame_path)
    second = frame_phone_screen(home, frame_path)
    canvas = presentation_background(wallpaper, (1440, 1920) if layout == 'portrait' else (1600, 1200))
    gap, margin = (48, 48) if layout == 'portrait' else (90, 90)
    scale = min((canvas.width - 2 * margin - gap) / (2 * first.width),
                (canvas.height - 2 * margin) / first.height)
    size = (round(first.width * scale), round(first.height * scale))
    x = (canvas.width - 2 * size[0] - gap) // 2
    y = (canvas.height - size[1]) // 2
    for phone in (first, second):
        phone = phone.resize(size, Image.Resampling.LANCZOS)
        shadow = Image.new('L', canvas.size)
        shadow.paste(phone.getchannel('A'), (x, y + 10))
        shade = Image.new('RGBA', canvas.size, (12, 10, 18, 0))
        shade.putalpha(shadow.filter(ImageFilter.GaussianBlur(16)).point(lambda a: round(a * 0.42)))
        canvas.alpha_composite(shade)
        canvas.alpha_composite(phone, (x, y))
        x += size[0] + gap
    return canvas.convert('RGB')


def phone_presentation(wallpaper, lock, home, layout='portrait', frame_path=None):
    """Fit two undistorted iPhone displays into the presentation canvas."""
    frame_path = frame_path or default_phone_frame()
    if frame_path is not None:
        return framed_phone_presentation(wallpaper, lock, home, layout, frame_path)
    if lock.size != home.size:
        raise ValueError('锁屏和桌面模板尺寸必须一致')
    canvas_size = (1440, 1920) if layout == 'portrait' else (1600, 1200)
    canvas = presentation_background(wallpaper, canvas_size)
    gap = 48 if layout == 'portrait' else 90
    margin_x = 48 if layout == 'portrait' else 90
    margin_y = 120 if layout == 'portrait' else 90
    # Keep the active display in its native aspect ratio. A slim presentation
    # frame makes the wallpaper easier to see in a two-device composition.
    screen_ratio = lock.width / lock.height
    rim_fraction = 0.0045
    available_width = (canvas.width - 2 * margin_x - gap) / 2
    height = int(min(available_width / (screen_ratio + 2 * rim_fraction),
                     (canvas.height - 2 * margin_y) / (1 + 2 * rim_fraction)))
    width = round(height * screen_ratio)
    rim = max(2, round(height * rim_fraction))
    screens = [im.resize((width, height), Image.Resampling.LANCZOS) for im in (lock, home)]
    x = (canvas.width - (2 * (width + 2 * rim) + gap)) // 2
    y = (canvas.height - height) // 2 - rim
    # Rounded corners are an approximation; keep the screen undistorted.
    radius = round(width * 0.065)
    for screen in screens:
        place_phone(canvas, screen, (x, y), radius, rim)
        x += width + 2 * rim + gap
    return canvas.convert('RGB')


def large_screen(wallpaper, kind):
    """Create a simplified tablet lock screen or computer desktop preview."""
    size = (1200, 900) if kind.startswith('tablet') else (1600, 900)
    if wallpaper.width / wallpaper.height < 0.9:
        screen = crop_image(wallpaper, size).filter(ImageFilter.GaussianBlur(35)).convert('RGBA')
        fitted = ImageOps.contain(wallpaper, size, method=Image.Resampling.LANCZOS)
        screen.paste(fitted, ((size[0] - fitted.width) // 2, (size[1] - fitted.height) // 2))
    else:
        screen = crop_image(wallpaper, size).convert('RGBA')
    draw = ImageDraw.Draw(screen)
    ink = adaptive_ink(screen, (size[0] // 4, 30, size[0] * 3 // 4, 260))
    if kind.endswith('lock'):
        # Adapt the same clock treatment used for phones to the wider display.
        sample = screen.resize((852, 1846), Image.Resampling.LANCZOS)
        mask = clock_mask(sample.size, sample)
        mask = mask.crop(mask.getbbox())
        height = 125 if kind == 'tablet-lock' else 110
        width = round(mask.width * height / mask.height)
        mask = mask.resize((width, height), Image.Resampling.LANCZOS)
        layer = Image.new('RGBA', mask.size, (*ink, 0))
        layer.putalpha(mask)
        screen.alpha_composite(layer, ((size[0] - width) // 2, 95))
        small = ImageFont.load_default(size=24)
        draw.text((size[0] // 2, 60), 'Saturday 19', font=small, fill=ink, anchor='mm')
    else:
        if kind == 'computer':
            draw.rectangle((0, 0, size[0], 30), fill=(35, 35, 42, 115))
            draw.text((20, 5), 'Desktop', font=ImageFont.load_default(size=18), fill=(240, 240, 245))
        # A restrained Dock preview makes the home screen distinguishable.
        cy = size[1] - 42
        cx = size[0] // 2
        draw.rounded_rectangle((cx - 140, cy - 30, cx + 140, cy + 30), radius=20,
                               fill=(110, 110, 120, 190))
        for i, color in enumerate(((85, 155, 210), (110, 175, 125), (225, 150, 90),
                                    (145, 120, 195), (190, 105, 135))):
            x = cx - 120 + i * 48
            draw.rounded_rectangle((x, cy - 19, x + 38, cy + 19), radius=9, fill=(*color, 255))
    return screen.convert('RGB')


def extra_presentation(devices):
    canvas = presentation_background(devices[0][1], (1800, 850))
    screens = []
    for kind, image in devices:
        if kind == 'tablet':
            screens.extend(large_screen(image, style) for style in ('tablet-lock', 'tablet-home'))
        else:
            screens.append(large_screen(image, kind))
    # Fit each display inside the available canvas while preserving its aspect ratio.
    max_width = (canvas.width - 160 - 60 * (len(screens) - 1)) // len(screens)
    fitted = []
    for screen in screens:
        scale = min(max_width / screen.width, 650 / screen.height)
        fitted.append(screen.resize((round(screen.width * scale), round(screen.height * scale)),
                                    Image.Resampling.LANCZOS))
    x = (canvas.width - sum(s.width + 20 for s in fitted) - 60 * (len(fitted) - 1)) // 2
    for screen in fitted:
        place_device(canvas, screen, (x, (canvas.height - screen.height) // 2 - 10), 24)
        x += screen.width + 80
    return canvas.convert('RGB')


def main():
    parser = argparse.ArgumentParser(description='生成锁屏、桌面、并排预览和笔记封面')
    parser.add_argument('wallpaper', type=Path)
    parser.add_argument('--output-dir', type=Path)
    parser.add_argument('--theme', help='画面主题，用于输出文件名；省略时从输入文件名推断')
    parser.add_argument('--cover', choices=SIZES, help='可选生成笔记封面')
    parser.add_argument('--phone-frame', type=Path, help='带透明屏幕开口的手机外框 PNG')
    parser.add_argument('--phone-layout', choices=('portrait', 'landscape'), default='portrait', help='手机双机预览画布方向，默认竖版')
    parser.add_argument('--home', type=Path, help='独立手机桌面壁纸，省略时使用输入壁纸')
    parser.add_argument('--tablet', type=Path, help='可选平板壁纸')
    parser.add_argument('--computer', type=Path, help='可选电脑壁纸')
    parser.add_argument('--focus', default='0.5,0.5', help='封面裁剪中心，两个 0 到 1 的数')
    parser.add_argument('--clock-font', help='可选的 TrueType/OpenType 时间字体路径')
    parser.add_argument('--clock-stretch', type=float, help='可选纵向拉长倍率，例如 1.3')
    args = parser.parse_args()
    if args.clock_stretch is not None and not 0.5 <= args.clock_stretch <= 2.5:
        parser.error('--clock-stretch 必须在 0.5 到 2.5 之间')
    try:
        focus = tuple(float(v) for v in args.focus.split(','))
        if len(focus) != 2 or not all(0 <= v <= 1 for v in focus):
            raise ValueError
    except ValueError:
        parser.error('--focus 必须为两个 0 到 1 的数，例如 0.6,0.4')
    output = args.output_dir or args.wallpaper.with_name(args.wallpaper.stem + '-预览')
    theme = args.theme if args.theme is not None else re.sub(
        r'^(?:\d{2}-)?|(?:-锁屏壁纸|-锁屏|-lockscreen)$', '', args.wallpaper.stem, flags=re.I)
    if not theme or theme in ('.', '..') or re.search(r'[<>:"/\\|?*\x00-\x1f]', theme) or theme[-1] in '. ':
        parser.error('主题必须是有效的文件名，请用 --theme 指定')
    names = [f'{theme}-整体预览图.png']
    if args.tablet or args.computer:
        names.append(f'{theme}-平板电脑预览图.png')
    if args.cover:
        names.append(f'{theme}-笔记封面.png')
    if any((output / name).exists() for name in names):
        parser.error('输出文件已存在，请指定新的 --output-dir')
    with Image.open(args.wallpaper) as source:
        image = ImageOps.exif_transpose(source).convert('RGB')
    def read_image(path):
        with Image.open(path) as source:
            return ImageOps.exif_transpose(source).convert('RGB')
    home_image = read_image(args.home) if args.home else image
    frame_path = args.phone_frame or default_phone_frame()
    if frame_path is None and sys.stdin.isatty():
        from setup_apple_frames import LICENSE, install_package
        print(f'默认外框尚未安装。Apple 许可：{LICENSE}', file=sys.stderr)
        answer = input('阅读并接受许可，下载 iPhone 17 Pro 外框？[y/N] ')
        if answer.strip().lower() == 'y':
            try:
                install_package('iPhone-17', default_only=True)
                frame_path = default_phone_frame()
            except (OSError, RuntimeError) as exc:
                parser.error(f'外框安装失败：{exc}')
    if frame_path is not None and not frame_path.is_file():
        parser.error(f'手机外框文件不存在：{frame_path}')
    if frame_path is None:
        print('未找到本机 iPhone 17 Pro 银色外框，使用示意边框。运行 scripts/setup_apple_frames.py --accept-license 安装。', file=sys.stderr)
    home = render_screen(home_image, TEMPLATES / '01-主屏幕透明模板.png', suppress_island=frame_path is not None)
    lock = render_screen(image, TEMPLATES / '02-锁屏透明模板.png', screen='lock',
                         font_path=args.clock_font, stretch=args.clock_stretch, suppress_island=frame_path is not None)
    results = [phone_presentation(image, lock, home, args.phone_layout, frame_path)]
    devices = [(kind, read_image(path)) for kind, path in
               (('tablet', args.tablet), ('computer', args.computer)) if path]
    if devices:
        results.append(extra_presentation(devices))
    if args.cover:
        results.append(crop_image(image, SIZES[args.cover], focus))
    output.mkdir(parents=True, exist_ok=True)
    for name, result in zip(names, results):
        with (output / name).open('xb') as destination:
            result.save(destination, 'PNG')
        print(output / name)


if __name__ == '__main__':
    main()
