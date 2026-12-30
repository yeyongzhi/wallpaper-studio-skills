---
name: xiaohongshu-wallpaper-preview
description: 将手机锁屏和桌面合成一张小红书壁纸展示图。包含平板或电脑壁纸时，可另生成一张大屏设备预览图。根据壁纸自适应调整时间和展示构图。
---

# 小红书壁纸预览

## 默认交付

- 手机壁纸输出一张「主题-整体预览图.png」，同一画布展示锁屏和主屏幕，两者保持各自比例。
- 有平板或电脑壁纸时，另输出一张「主题-平板电脑预览图.png」，将提供的大屏预览放在同一画布。没有对应壁纸时不生成大屏预览。
- 笔记封面仅在用户要求时额外生成，命名为「主题-笔记封面.png」。保留原始壁纸。
- 图片命名统一带主题和用途；锁屏、桌面预览如单独生成分别命名为「主题-锁屏预览图.png」「主题-桌面预览图.png」。多设备或版本追加区分信息，避免重名，不覆盖已有成品。

## 展示与排版

- 先查看壁纸，识别主体、留白、色彩和光线。选择柔和渐变、虚化壁纸或协调的背景，避免背景抢占主体。
- 手机整体预览默认使用 1440×1920 的 3:4 竖版画布，锁屏在左、桌面在右。按可用宽高等比计算设备尺寸，保持统一边框、间距和柔和阴影。不要为了填满画布改变屏幕宽高比。需要横版时使用 `--phone-layout landscape`，画布为 1600×1200。
- 手机外框以 iPhone 17 Pro 的 71.9×150.0 毫米机身为基准，依据 1206×2622 像素和 460 ppi 估算有效屏幕尺寸约 66.6×144.8 毫米，按比例计算边框厚度。圆角为近似示意。参考 [Apple iPhone 17 Pro 技术规格](https://support.apple.com/zh-cn/125090)。
- 默认屏幕模板为 852×1846，宽高比约 0.462。Apple 列出的现代 iPhone 逻辑屏幕包括 393×852、390×844 和 430×932 点，宽高比约 0.461–0.462。此模板适合现代全面屏示意。设备边框和画布留白不计入屏幕比例。其他机型需另做匹配的界面模板，避免直接拉伸现有模板。
- 检查最终图时分别核对屏幕比例与整张展示图比例。壁纸按模板等比裁剪，重要主体被裁切时先调整原图取景。
- 平板和电脑根据各自屏幕比例布置。平板可展示锁屏与主屏幕，电脑展示桌面。空间不足时调整展示画布和设备大小。
- iPhone 默认使用随附透明模板中的大号 18:22 衬线时钟和中文日期（19 周六 06:50），保持现有字形、比例和间距；日期和时间为固定示例。不要重新绘制或替换为其他字体，除非用户要求。
- 时钟宽度以模板为上限。拉伸只改变高度，保持横向宽度不变。调整后检查字形和组件区域的间距。
- 时间、日期、状态栏、主屏标签和底部指示条根据局部壁纸选择协调的深浅色调。锁屏快捷按钮保留半透明底和白色图标，主屏应用图标保留原色；检查局部对比度和主体遮挡。
- 保持系统界面辨识度，按设备调整状态栏、快捷按钮和 Dock。预览是示意，实际系统样式随版本和设置变化。
- 随附的 852×1846 透明模板参考 iPhone 布局制作：锁屏含日期、时间、状态栏和快捷按钮；主屏使用 Apple 在 App Store 发布的应用图标，并含状态栏和 Dock。时间和日期为固定样例，整体为示意效果，不是真机截图。
- 屏幕尺寸依据 [Apple iOS 尺寸表](https://developer.apple.com/design/human-interface-guidelines/widgets#iOS-dimensions) 和 [Apple App 预览规格](https://developer.apple.com/help/app-store-connect/reference/app-information/app-preview-specifications)。尺寸为逻辑点，模板按比例近似。
- 参考 [Apple 锁屏自定义说明](https://support.apple.com/en-lamr/guide/iphone/iph4d0e6c351/ios) 和 [Apple 排版指南](https://developer.apple.com/design/human-interface-guidelines/typography)，结合壁纸实际情况调整。

## 执行

需要 Python 3 和 Pillow。在技能目录运行：

```powershell
python scripts/render_previews.py '锁屏.png' --home '手机桌面.png' --theme '企鹅冰淇淋车'
python scripts/render_previews.py '锁屏.png' --home '手机桌面.png' --tablet '平板.png' --computer '电脑.png' --output-dir '展示图'
python scripts/render_previews.py '锁屏.png' --clock-font 'C:/Windows/Fonts/segoeuil.ttf' --clock-stretch 1.4
```

输入为手机锁屏。省略 --home 时使用同一张壁纸展示主屏幕。平板和电脑参数可单独使用。脚本默认输出到原图旁的「原文件名-预览」目录，已有同名输出时请指定新目录。

- `--theme` 指定主题，脚本输出「主题-整体预览图.png」和按需生成的「主题-笔记封面.png」等；省略时从输入文件名推断，推断不准确时必须显式指定。不同版本或设备应使用可区分的主题标识或输出目录。
- `--phone-layout portrait` 为默认竖版；`--phone-layout landscape` 可选择横版。两种模式均保持屏幕等比。
- `--clock-font` 指定本机字体文件；省略时使用已确认的模板时间字形。
- `--clock-stretch` 控制时间字形纵横比例，范围 0.5–2.5，数值越大越修长。
- 用户要求笔记封面时使用 `--cover portrait`，默认尺寸 1242×1660。可选 portrait-small、square、landscape、landscape-large、wide。用 `--focus 0.6,0.4` 调整封面裁剪中心。

交付前目视检查设备比例、主体裁切、时间对比度和整体协调性。自动排版使用局部平均色和可用字体，复杂壁纸可能需要指定字体或调整输入取景。报告输出路径。
