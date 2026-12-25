---
name: wallpaper-production
description: Produce composed PNG wallpapers from a source image, including crop planning, resolution assessment, optional enhancement and final validation. Use for adapting images to phone, tablet and desktop wallpaper presets.
---

# 壁纸制作

## 默认目标

以原图为基础制作自然、统一、现代、优雅的壁纸。读取同级 [wallpaper-output-spec](../wallpaper-output-spec/SKILL.md) 和 `presets.json` 获取格式与尺寸。默认仅输出一张 iPhone 2K PNG，用户指定的机型、方向和尺寸优先。

## 制作流程

1. 查看原图，处理照片方向信息，识别主体、光线、地平线、纹理和重要细节。确认目标比例及屏幕时钟、图标等可能遮挡的区域。
2. 为每个比例选择尽可能大的裁剪区域，保留主体及有意义的环境。横图转竖屏时移动取景框，利用自然留白和引导线。避免切断面部、文字和关键建筑线条。组图保持色调与视觉重心协调。
3. 评估裁剪后的像素尺寸、放大倍率和保留面积。可用下方工具估算。像素足够且视觉清晰时直接裁剪缩放。像素不足时先考虑其他取景或更高分辨率原图。
4. 用户允许增强时，可使用可用的超分辨率工具处理清晰度不足的区域。保留原始版本，对比纹理、边缘和伪影。超分可能生成推测细节，无法保证恢复真实细节。工具不可用时说明限制，继续完成可行的裁剪输出。
5. 裁剪会丢失关键内容且其他取景无法解决时，说明取舍并征得用户同意后才进行 AI 扩图或补绘。优先延展天空、水面等连续区域，尽量保留原图像素。扩图后检查接缝、透视和光照。生成式修改使用环境中适用的图像工具，并遵循其使用规范。
6. 等比例缩放到目标尺寸，导出不透明 RGB PNG，优先 sRGB。避免拉伸、过度锐化和任意滤镜。输出文件包含主题与用途，如 `主题-锁屏壁纸.png`、`主题-桌面壁纸.png`；多设备、尺寸或版本追加区分标识。工具自动生成的名称不符合时，在交付前安全重命名，确保不覆盖已有输出。保留原文件。
7. 逐张目视检查构图、清晰度、边缘和主体完整性，使用规格技能的工具核对 PNG 与像素尺寸。报告输出路径、尺寸及明显的放大或生成式修改。未完成的检查如实说明。

## 裁剪与评估工具

[scripts/crop_wallpapers.py](scripts/crop_wallpapers.py) 需要 Python 3 和 Pillow，读取同级规格技能的预设。工具负责计算、裁剪、缩放和导出，构图位置由执行者查看原图后决定。脚本不提供 AI 超分或扩图功能。

在本技能目录执行以下命令。

```powershell
python scripts/crop_wallpapers.py source.jpg --analyze-only --focus 0.68,0.42
python scripts/crop_wallpapers.py source.jpg --output-dir output --focus 0.68,0.42
python scripts/crop_wallpapers.py source.jpg --output-dir output --device windows --device ipad --tier 1k
python scripts/crop_wallpapers.py source.jpg --output-dir output --device ipad --orientation portrait
python scripts/crop_wallpapers.py source.jpg --output-dir output --size 1440x3200
```

`--analyze-only` 输出裁剪框、裁剪尺寸、目标尺寸、缩放倍率和保留面积比例。倍率大于 1 表示需要放大，保留面积比例较低时检查主体是否仍完整。两项指标均无法直接衡量审美或清晰度。

`--focus` 使用方向纠正后的原图归一化坐标，左上角为 `(0,0)`，右下角为 `(1,1)`。可用 `--focus-for iphone=0.65,0.4` 单独指定机型取景中心。省略时从中心开始。工具默认使用高质量重采样，透明区域合成到白底。需要其他透明处理时另行选择合适的导出方式。
