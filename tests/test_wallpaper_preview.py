import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    Image = None

ROOT = Path(__file__).resolve().parents[1]
PREVIEW = ROOT / 'skills/xiaohongshu-wallpaper-preview'


@unittest.skipIf(Image is None, 'Pillow is required')
class PreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location('render_previews', PREVIEW / 'scripts/render_previews.py')
        cls.preview = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.preview)

    def test_tinted_ink_and_clock_proportions(self):
        light = Image.new('RGB', (852, 1846), (240, 220, 195))
        dark = Image.new('RGB', light.size, (20, 35, 60))
        box = (145, 218, 707, 380)
        self.assertLess(sum(self.preview.adaptive_ink(light, box)), sum(self.preview.adaptive_ink(dark, box)))
        self.assertNotEqual(self.preview.adaptive_ink(light, box), (0, 0, 0))
        self.assertNotEqual(self.preview.adaptive_ink(dark, box), (255, 255, 255))
        normal = self.preview.clock_mask(light.size, light, stretch=1).getbbox()
        tall = self.preview.clock_mask(light.size, light, stretch=1.5).getbbox()
        self.assertGreater(tall[3] - tall[1], normal[3] - normal[1])
        self.assertEqual(tall[2] - tall[0], normal[2] - normal[0])
        date = self.preview.date_mask(self.preview.Image.open(
            PREVIEW / 'templates/02-锁屏透明模板.png').convert('RGBA').getchannel('A')).getbbox()
        self.assertGreater(date[3] - date[1], 40)

    def test_lock_render(self):
        wallpaper = Image.new('RGB', (300, 600), (90, 130, 170))
        result = self.preview.render_screen(wallpaper, PREVIEW / 'templates/02-锁屏透明模板.png', 'lock')
        self.assertEqual(result.size, (852, 1846))
        self.assertEqual(result.mode, 'RGB')

    def test_transparent_templates_and_adaptive_interface(self):
        for name in ('01-主屏幕透明模板.png', '02-锁屏透明模板.png'):
            with Image.open(PREVIEW / 'templates' / name) as template:
                self.assertEqual(template.convert('RGBA').getpixel((426, 900))[3], 0)
        template = PREVIEW / 'templates/02-锁屏透明模板.png'
        light = self.preview.render_screen(Image.new('RGB', (852, 1846), (245, 245, 245)), template, 'lock')
        dark = self.preview.render_screen(Image.new('RGB', (852, 1846), (20, 20, 20)), template, 'lock')
        mask = self.preview.clock_mask((852, 1846), light)
        x, y = next((x, y) for y in range(245, 455) for x in range(100, 750)
                    if mask.getpixel((x, y)) > 250)
        self.assertLess(sum(light.getpixel((x, y))), sum(dark.getpixel((x, y))))

    def test_theme_names_and_collision_protection(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            source = folder / '01-企鹅冰淇淋车-锁屏壁纸.png'
            Image.new('RGB', (300, 600), (245, 220, 200)).save(source)
            output = folder / 'out'
            cmd = [sys.executable, str(PREVIEW / 'scripts/render_previews.py'),
                   str(source), '--output-dir', str(output), '--cover', 'portrait']
            first = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
            self.assertEqual(first.returncode, 0, first.stderr)
            preview = output / '企鹅冰淇淋车-整体预览图.png'
            cover = output / '企鹅冰淇淋车-笔记封面.png'
            self.assertTrue(preview.is_file())
            self.assertTrue(cover.is_file())
            original = preview.read_bytes()
            repeat = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
            self.assertNotEqual(repeat.returncode, 0)
            self.assertEqual(original, preview.read_bytes())
            explicit = subprocess.run(cmd + ['--theme', '另一主题'], capture_output=True,
                                      text=True, encoding='utf-8', errors='replace')
            self.assertEqual(explicit.returncode, 0, explicit.stderr)
            self.assertTrue((output / '另一主题-整体预览图.png').is_file())

    def test_grouped_presentations(self):
        wallpaper = Image.new('RGB', (300, 600), (90, 130, 170))
        phone = self.preview.phone_presentation(wallpaper, wallpaper, wallpaper)
        large = self.preview.extra_presentation([('tablet', wallpaper), ('computer', wallpaper)])
        self.assertEqual(phone.size, (1440, 1920))
        landscape = self.preview.phone_presentation(wallpaper, wallpaper, wallpaper, 'landscape')
        self.assertEqual(landscape.size, (1600, 1200))
        self.assertEqual(large.size, (1800, 850))

    def test_default_phone_frame_lookup(self):
        with tempfile.TemporaryDirectory() as tmp:
            templates = Path(tmp)
            self.assertIsNone(self.preview.default_phone_frame(templates))
            product = templates / 'product-bezels/iPhone-17/PNG/iPhone 17 Pro - Silver - Portrait.png'
            product.parent.mkdir(parents=True)
            product.touch()
            self.assertEqual(self.preview.default_phone_frame(templates), product)
            local = templates / 'phone-frames/iphone-17-pro-silver.png'
            local.parent.mkdir()
            local.touch()
            self.assertEqual(self.preview.default_phone_frame(templates), local)


if __name__ == '__main__':
    unittest.main()
