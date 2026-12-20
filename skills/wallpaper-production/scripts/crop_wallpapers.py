"""Crop an image to wallpaper presets using Pillow. Inspect results visually."""

import argparse
import io
import json
import math
import sys
from pathlib import Path

try:
    from PIL import Image, ImageCms, ImageOps
except ImportError:
    sys.exit('Pillow is required: python -m pip install Pillow')


PRESET_PATH = Path(__file__).resolve().parents[2] / 'wallpaper-output-spec' / 'presets.json'


def parse_focus(value):
    try:
        x, y = map(float, value.split(','))
    except ValueError as exc:
        raise ValueError('focus must be x,y') from exc
    if not all(math.isfinite(n) and 0 <= n <= 1 for n in (x, y)):
        raise ValueError('focus coordinates must be between 0 and 1')
    return x, y


def parse_size(value):
    try:
        width, height = map(int, value.lower().split('x'))
    except ValueError as exc:
        raise ValueError('size must be WIDTHxHEIGHT') from exc
    if width <= 0 or height <= 0:
        raise ValueError('size must be positive')
    return width, height


def crop_box(source_size, target_size, focus):
    sw, sh = source_size
    tw, th = target_size
    if sw * th > sh * tw:
        cw, ch = sh * tw / th, float(sh)
    else:
        cw, ch = float(sw), sw * th / tw
    left = min(max(focus[0] * sw - cw / 2, 0), sw - cw)
    top = min(max(focus[1] * sh - ch / 2, 0), sh - ch)
    return left, top, min(sw, left + cw), min(sh, top + ch)


def load_rgb(path):
    with Image.open(path) as source:
        image = ImageOps.exif_transpose(source)
        profile = image.info.get('icc_profile')
        alpha = image.convert('RGBA').getchannel('A') if ('A' in image.getbands() or 'transparency' in image.info) else None
        if profile:
            try:
                color = image if image.mode in ('RGB', 'CMYK', 'LAB', 'L') else image.convert('RGB')
                rgb = ImageCms.profileToProfile(color, ImageCms.ImageCmsProfile(io.BytesIO(profile)),
                                                ImageCms.createProfile('sRGB'), outputMode='RGB')
            except (ValueError, OSError, ImageCms.PyCMSError) as exc:
                raise ValueError('cannot convert embedded color profile to sRGB') from exc
        else:
            rgb = image.convert('RGB')
        if alpha is not None:
            background = Image.new('RGB', rgb.size, 'white')
            background.paste(rgb, mask=alpha)
            rgb = background
        return rgb


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--output-dir', type=Path)
    parser.add_argument('--analyze-only', action='store_true', help='Report crop dimensions and scaling without exporting')
    parser.add_argument('--device', action='append', help='Repeat for multiple devices; default: iphone')
    parser.add_argument('--tier', choices=('1k', '2k', 'native'), default=None)
    parser.add_argument('--orientation', choices=('portrait', 'landscape'), help='Override preset orientation')
    parser.add_argument('--size', help='Custom WIDTHxHEIGHT; cannot be combined with --device')
    parser.add_argument('--focus', default='0.5,0.5', help='Normalized crop center x,y')
    parser.add_argument('--focus-for', action='append', default=[], help='Per-device center, e.g. iphone=0.7,0.4')
    args = parser.parse_args()
    if not args.analyze_only and args.output_dir is None:
        parser.error('--output-dir is required for export')
    try:
        presets = json.loads(PRESET_PATH.read_text(encoding='utf-8'))
        if args.size and args.device:
            raise ValueError('--size cannot be combined with --device')
        if args.size and args.orientation:
            raise ValueError('--size already specifies orientation')
        devices = list(dict.fromkeys(args.device or ['iphone'])) if not args.size else ['custom']
        if not args.size and any(device not in presets for device in devices):
            raise ValueError('unknown device; choose from ' + ', '.join(presets))
        focus = parse_focus(args.focus)
        overrides = {}
        for entry in args.focus_for:
            device, sep, point = entry.partition('=')
            if not sep or device not in devices:
                raise ValueError('--focus-for must name a selected device')
            overrides[device] = parse_focus(point)
        custom = parse_size(args.size) if args.size else None
        jobs = []
        for device in devices:
            tier = args.tier or ('native' if device != 'custom' and 'native' in presets[device] else '2k')
            if not custom and tier not in presets[device]:
                raise ValueError(f'{device} has no {tier} size')
            size = custom or tuple(presets[device][tier])
            if args.orientation and ((args.orientation == 'portrait' and size[0] > size[1]) or
                                     (args.orientation == 'landscape' and size[0] < size[1])):
                size = size[::-1]
            label = 'custom' if custom else f'{device}_{tier}'
            path = (args.output_dir or Path('.')) / f'{args.source.stem}_{label}_{size[0]}x{size[1]}.png'
            if not args.analyze_only and path.exists():
                raise ValueError(f'output already exists: {path}')
            jobs.append((device, size, path))
        if args.analyze_only:
            with Image.open(args.source) as source:
                source_size = ImageOps.exif_transpose(source).size
            reports = []
            for device, size, _ in jobs:
                box = crop_box(source_size, size, overrides.get(device, focus))
                cw, ch = box[2] - box[0], box[3] - box[1]
                reports.append({'device': device, 'source': source_size, 'target': size,
                                'crop_box': [round(v, 2) for v in box],
                                'crop_size': [round(cw, 2), round(ch, 2)],
                                'scale': round(size[0] / cw, 3),
                                'retained_area': round(cw * ch / (source_size[0] * source_size[1]), 3)})
            print(json.dumps(reports, ensure_ascii=False, indent=2))
            return 0
        image = load_rgb(args.source)
        args.output_dir.mkdir(parents=True, exist_ok=True)
        for device, size, path in jobs:
            box = crop_box(image.size, size, overrides.get(device, focus))
            if box[2] - box[0] < size[0] or box[3] - box[1] < size[1]:
                print(f'Warning: upscaling crop for {device}', file=sys.stderr)
            result = image.resize(size, Image.Resampling.LANCZOS, box=box)
            with path.open('xb') as output:
                result.save(output, format='PNG')
            print(path)
    except (OSError, ValueError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
