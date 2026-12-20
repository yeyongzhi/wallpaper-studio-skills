"""Resolve wallpaper presets and check PNG structure and dimensions."""

import argparse
import json
import struct
import sys
import zlib
from pathlib import Path


PRESETS = json.loads((Path(__file__).resolve().parent.parent / 'presets.json').read_text(encoding='utf-8'))
PNG_SIGNATURE = b'\x89PNG\r\n\x1a\n'


def dimensions(args):
    if (args.width is None) != (args.height is None):
        raise ValueError('--width and --height must be provided together')
    if args.width is not None:
        if args.width <= 0 or args.height <= 0:
            raise ValueError('width and height must be positive')
        if args.orientation:
            raise ValueError('custom dimensions already specify orientation')
        return args.width, args.height
    if args.device:
        preset = PRESETS[args.device]

        if args.tier not in preset:
            raise ValueError(f'{args.device} has no {args.tier} size; specify dimensions or a supported tier')
        width, height = preset[args.tier]
        orientation = args.orientation or preset['orientation']
        if (orientation == 'portrait' and width > height) or (orientation == 'landscape' and width < height):
            width, height = height, width
        return width, height
    if args.orientation or args.tier_explicit:
        raise ValueError('--device is required for tier or orientation')
    return None


def png_dimensions(path):
    """Check chunk CRCs and basic structure without decoding pixel data."""
    with path.open('rb') as stream:
        if stream.read(8) != PNG_SIGNATURE:
            raise ValueError('not a PNG file')
        size = None
        has_data = False
        while True:
            header = stream.read(8)
            if len(header) != 8:
                raise ValueError('missing or truncated PNG chunk')
            length, kind = struct.unpack('>I4s', header)
            if length > 0x7fffffff:
                raise ValueError('invalid PNG chunk length')
            if size is None and (kind != b'IHDR' or length != 13):
                raise ValueError('invalid PNG header')
            if size is not None and kind == b'IHDR':
                raise ValueError('duplicate PNG header')
            crc = zlib.crc32(kind)
            remaining = length
            ihdr = b''
            while remaining:
                block = stream.read(min(remaining, 65536))
                if not block:
                    raise ValueError('truncated PNG chunk')
                crc = zlib.crc32(block, crc)
                if kind == b'IHDR':
                    ihdr += block
                remaining -= len(block)
            checksum = stream.read(4)
            if len(checksum) != 4 or struct.unpack('>I', checksum)[0] != crc & 0xffffffff:
                raise ValueError('invalid PNG chunk CRC')
            if kind == b'IHDR':
                size = struct.unpack('>II', ihdr[:8])
                if not all(0 < value <= 0x7fffffff for value in size):
                    raise ValueError('invalid PNG dimensions')
            elif kind == b'IDAT':
                has_data = has_data or length > 0
            elif kind == b'IEND':
                if length or not has_data or stream.read(1):
                    raise ValueError('invalid PNG end or missing image data')
                return size


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('list', help='list device presets')
    spec = commands.add_parser('spec', help='resolve target dimensions')
    spec.add_argument('device', choices=PRESETS)
    check = commands.add_parser('check', help='check PNG structure and optional target size')
    check.add_argument('file', type=Path)
    check.add_argument('--device', choices=PRESETS)
    for command in (spec, check):
        command.add_argument('--tier', choices=('1k', '2k', 'native'))
        command.add_argument('--orientation', choices=('portrait', 'landscape'))
        command.add_argument('--width', type=int)
        command.add_argument('--height', type=int)
    args = parser.parse_args()
    if args.command == 'list':
        print(json.dumps(PRESETS, ensure_ascii=False, indent=2))
        return 0
    args.tier_explicit = args.tier is not None
    args.tier = args.tier or ('native' if args.device and 'native' in PRESETS[args.device] else '2k')
    try:
        target = dimensions(args)
        if args.command == 'spec':
            print(f'{target[0]}x{target[1]}')
        else:
            actual = png_dimensions(args.file)
            if target and actual != target:
                raise ValueError(f'size mismatch: expected {target}, got {actual}')
            print(f'OK PNG {actual[0]}x{actual[1]}')
    except (OSError, ValueError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
