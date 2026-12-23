---
name: xiaohongshu-wallpaper-preview
description: 将手机锁屏和桌面合成一张小红书壁纸展示图。包含平板或电脑壁纸时，可另生成一张大屏设备预览图。根据壁纸自适应调整时间和展示构图。
---

# 小红书壁纸预览

## 默认交付

- 手机壁纸输出一张「手机壁纸预览图.png」，同一画布展示锁屏和主屏幕，两者保持各自比例。
- 有平板或电脑壁纸时，另输出一张「平板电脑壁纸预览图.png」，将提供的大屏预览放在同一画布。没有对应壁纸时不生成大屏预览。
- 笔记封面仅在用户要求时额外生成。保留原始壁纸。

## 展示与排版

- 先查看壁纸，识别主体、留白、色彩和光线。选择柔和渐变、虚化壁纸或协调的背景，避免背景抢占主体。
- 手机锁屏与桌面并排展示，保持适当间距、统一边框和柔和阴影。按比例缩放，避免拉伸壁纸或裁断主体。
- 平板和电脑根据各自屏幕比例布置。平板可展示锁屏与主屏幕，电脑展示桌面。空间不足时调整展示画布和设备大小。
- 锁屏时间根据局部背景选择协调的深浅色调，避免固定纯黑纯白。可调整字体、字重、字号和纵向拉伸，避开主体，检查可读性和日期间距。
- 保持系统界面辨识度，按设备调整状态栏、快捷按钮和 Dock。预览是示意，实际系统样式随版本和设置变化。
- 参考 [Apple 锁屏自定义说明](https://support.apple.com/en-lamr/guide/iphone/iph4d0e6c351/ios) 和 [Apple 排版指南](https://developer.apple.com/design/human-interface-guidelines/typography)，结合壁纸实际情况调整。

## 执行

需要 Python 3 和 Pillow。在技能目录运行：

```powershell
python scripts/render_previews.py '锁屏.png' --home '手机桌面.png'
python scripts/render_previews.py '锁屏.png' --home '手机桌面.png' --tablet '平板.png' --computer '电脑.png' --output-dir '展示图'
python scripts/render_previews.py '锁屏.png' --clock-font 'C:/Windows/Fonts/segoeuil.ttf' --clock-stretch 1.4
```

输入为手机锁屏。省略 --home 时使用同一张壁纸展示主屏幕。平板和电脑参数可单独使用。脚本默认输出到原图旁的「原文件名-预览」目录，已有同名输出时请指定新目录。

- `--clock-font` 指定本机字体文件，省略时自动选择。
- `--clock-stretch` 控制时间字形纵横比例，范围 0.5–2.5，数值越大越修长。
- 用户要求笔记封面时使用 `--cover portrait`，默认尺寸 1242×1660。可选 portrait-small、square、landscape、landscape-large、wide。用 `--focus 0.6,0.4` 调整封面裁剪中心。

交付前目视检查设备比例、主体裁切、时间对比度和整体协调性。自动排版使用局部平均色和可用字体，复杂壁纸可能需要指定字体或调整输入取景。报告输出路径。
