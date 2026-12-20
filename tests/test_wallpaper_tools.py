import json
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    Image = None


ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / 'skills/wallpaper-output-spec/scripts/wallpaper_spec.py'
CROP = ROOT / 'skills/wallpaper-production/scripts/crop_wallpapers.py'
PRESETS = ROOT / 'skills/wallpaper-output-spec/presets.json'


def run_script(script, *args):
    return subprocess.run([sys.executable, str(script), *map(str, args)], capture_output=True, text=True)


def chunk(kind, data):
    return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xffffffff)


class SpecTests(unittest.TestCase):
    def test_presets(self):
        presets = json.loads(PRESETS.read_text(encoding='utf-8'))
        for device, preset in presets.items():
            for tier in ('1k', '2k'):
                with self.subTest(device=device, tier=tier):
                    result = run_script(SPEC, 'spec', device, '--tier', tier)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout.strip(), 'x'.join(map(str, preset[tier])))

    def test_apple_native_sizes(self):
        for device, size in [('iphone-duo-inner', '1878x2670'), ('iphone-duo-outer', '1398x2034'),
                             ('ipad-pro-13-m5', '2064x2752'), ('macbook-pro-14-m5', '3024x1964')]:
            result = run_script(SPEC, 'spec', device)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), size)
        result = run_script(SPEC, 'spec', 'iphone-duo-inner', '--orientation', 'landscape')
        self.assertEqual(result.stdout.strip(), '2670x1878')
        self.assertNotEqual(run_script(SPEC, 'spec', 'iphone', '--tier', 'native').returncode, 0)

    def test_png_check(self):
        data = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 2, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(b'\x00\xff\x00\x00')) + chunk(b'IEND', b''))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'test.png'
            path.write_bytes(data)
            self.assertEqual(run_script(SPEC, 'check', path, '--width', 1, '--height', 1).returncode, 0)
            self.assertNotEqual(run_script(SPEC, 'check', path, '--width', 2, '--height', 1).returncode, 0)
            path.write_bytes(data[:-1])
            self.assertNotEqual(run_script(SPEC, 'check', path).returncode, 0)


@unittest.skipIf(Image is None, 'Pillow is required for crop tests')
class CropTests(unittest.TestCase):
    def test_default_iphone_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'source.png'
            Image.new('RGB', (40, 80)).save(source)
            result = run_script(CROP, source, '--analyze-only')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual([job['device'] for job in json.loads(result.stdout)], ['iphone'])

    def test_analysis_and_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'source.png'
            image = Image.new('RGB', (400, 200), 'blue')
            image.paste('red', (300, 0, 400, 200))
            image.save(source)
            args = [source, '--size', '50x100', '--focus', '0.9,0.5']
            result = run_script(CROP, *args, '--analyze-only')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)[0]['crop_size'], [100, 200])
            result = run_script(CROP, *args, '--output-dir', root / 'out')
            self.assertEqual(result.returncode, 0, result.stderr)
            with Image.open(next((root / 'out').glob('*.png'))) as output:
                self.assertEqual(output.size, (50, 100))
                self.assertEqual(output.getpixel((25, 50)), (255, 0, 0))
            self.assertNotEqual(run_script(CROP, *args, '--output-dir', root / 'out').returncode, 0)


if __name__ == '__main__':
    unittest.main()
