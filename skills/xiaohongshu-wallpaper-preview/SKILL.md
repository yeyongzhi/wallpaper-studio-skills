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
- iPhone 默认使用随附透明模板中的大号 18:22 衬线时钟和日期，保持现有字形、比例和间距；日期和时间为固定示例。不要重新绘制或替换为其他字体，除非用户要求。
- 时钟宽度以模板为上限。拉伸只改变高度，保持横向宽度不变。调整后检查字形和组件区域的间距。
- 时间、日期、状态栏、主屏标签和底部指示条根据局部壁纸选择协调的深浅色调。锁屏快捷按钮保留半透明底和白色图标，主屏应用图标保留原色；检查局部对比度和主体遮挡。
- 保持系统界面辨识度，按设备调整状态栏、快捷按钮和 Dock。预览是示意，实际系统样式随版本和设置变化。
- 随附的 852×1846 透明模板参考 iPhone 布局制作：锁屏含日期、时间、状态栏和快捷按钮；主屏使用 Apple 在 App Store 发布的应用图标，并含状态栏和 Dock。时间和日期为固定样例，整体为示意效果，不是真机截图。
- 参考 [Apple 锁屏自定义说明](https://support.apple.com/en-lamr/guide/iphone/iph4d0e6c351/ios) 和 [Apple 排版指南](https://developer.apple.com/design/human-interface-guidelines/typography)，结合壁纸实际情况调整。

## 执行

需要 Python 3 和 Pillow。在技能目录运行：

```powershell
python scripts/render_previews.py '锁屏.png' --home '手机桌面.png'
python scripts/render_previews.py '锁屏.png' --home '手机桌面.png' --tablet '平板.png' --computer '电脑.png' --output-dir '展示图'
python scripts/render_previews.py '锁屏.png' --clock-font 'C:/Windows/Fonts/segoeuil.ttf' --clock-stretch 1.4
```

输入为手机锁屏。省略 --home 时使用同一张壁纸展示主屏幕。平板和电脑参数可单独使用。脚本默认输出到原图旁的「原文件名-预览」目录，已有同名输出时请指定新目录。

- `--clock-font` 指定本机字体文件；省略时使用已确认的模板时间字形。
- `--clock-stretch` 控制时间字形纵横比例，范围 0.5–2.5，数值越大越修长。
- 用户要求笔记封面时使用 `--cover portrait`，默认尺寸 1242×1660。可选 portrait-small、square、landscape、landscape-large、wide。用 `--focus 0.6,0.4` 调整封面裁剪中心。

交付前目视检查设备比例、主体裁切、时间对比度和整体协调性。自动排版使用局部平均色和可用字体，复杂壁纸可能需要指定字体或调整输入取景。报告输出路径。
