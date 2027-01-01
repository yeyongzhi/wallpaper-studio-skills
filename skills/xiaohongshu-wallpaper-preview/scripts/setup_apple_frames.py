"""Download Apple Product Bezels locally after the user accepts the license."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import urllib.request

TEMPLATES = Path(__file__).resolve().parents[1] / 'templates'
LICENSE = ('https://developer.apple.com/support/downloads/terms/apple-design-resources/'
           'Apple-Design-Resources-License-20230621-English.pdf')
BASE = 'https://devimages-cdn.apple.com/design/resources/download/Bezel-'
PACKAGES = ('iPhone-17', 'iPhone-18', 'iPhone-Duo', 'iPad-(A16)',
            'iPad-Air-(M4)', 'iPad-mini-(A20-Pro)', 'iPad-Pro-(M5)',
            'MacBook-Air-M5', 'MacBook-Pro-M5', 'iMac-M4')
DEFAULT_NAME = 'iPhone 17 Pro - Silver - Portrait.png'


def find_extractor():
    for command in ('7zz', '7z', '7z.exe'):
        found = shutil.which(command)
        if found:
            return found
    for variable in ('ProgramFiles', 'ProgramFiles(x86)'):
        if os.environ.get(variable):
            path = Path(os.environ[variable]) / '7-Zip/7z.exe'
            if path.is_file():
                return str(path)
    raise RuntimeError('需要支持 DMG/HFS 的新版 7-Zip（7z 或 7zz）。')


def install_package(package, templates=TEMPLATES, default_only=False):
    if package not in PACKAGES:
        raise ValueError('未知 Apple 外框包')
    extractor = find_extractor()
    with tempfile.TemporaryDirectory(prefix='apple-bezels-') as temp:
        root = Path(temp)
        dmg = root / 'bezels.dmg'
        url = BASE + package + '.dmg'
        with urllib.request.urlopen(url, timeout=180) as response, dmg.open('wb') as output:
            shutil.copyfileobj(response, output)
        extracted = root / 'extracted'
        extracted.mkdir()
        pattern = '-ir!' + DEFAULT_NAME if default_only else '-ir!*.png'
        try:
            subprocess.run([extractor, 'x', str(dmg), '-o' + str(extracted), pattern, '-y'],
                           check=True, capture_output=True)
        except subprocess.CalledProcessError as exc:
            raise RuntimeError('7-Zip 无法解包 Apple DMG，请更新到支持 DMG/HFS 的版本。') from exc
        files = [p for p in extracted.rglob('*.png') if 'PNG' in p.parts]
        if default_only:
            files = [p for p in files if p.name == DEFAULT_NAME]
        if not files:
            raise RuntimeError('压缩包中未找到预期 PNG，请检查 Apple 资源版本。')
        for source in files:
            if default_only:
                target = templates / 'phone-frames/iphone-17-pro-silver.png'
            else:
                target = templates / 'product-bezels' / package / source.parent.name / source.name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
    return len(files)


def main():
    parser = argparse.ArgumentParser(description='从 Apple 下载本机外框资源')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--all', action='store_true', help='下载全部支持的机型包')
    group.add_argument('--package', choices=PACKAGES, help='下载指定机型包')
    parser.add_argument('--accept-license', action='store_true', help='确认已阅读并接受 Apple 许可')
    args = parser.parse_args()
    print('Apple Design Resources 许可：', LICENSE)
    if not args.accept_license:
        parser.error('阅读并接受许可后，请添加 --accept-license')
    packages = PACKAGES if args.all else (args.package or 'iPhone-17',)
    try:
        for package in packages:
            count = install_package(package, default_only=not args.all and not args.package)
            print(package, '已安装', count, '张 PNG')
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f'外框安装失败：{exc}\n')


if __name__ == '__main__':
    main()
