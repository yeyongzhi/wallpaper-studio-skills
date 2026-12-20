---
name: wallpaper-output-spec
description: Define and verify PNG wallpaper dimensions for iPhone, iPad and Mac models, including iPhone Duo inner and outer displays. Use when selecting device sizes, exporting or checking wallpapers.
---

# 壁纸输出规格

## 默认行为

- 默认仅输出一张 iPhone 竖屏壁纸，使用通用 `iphone` 2K 预设（1440×3120）。不自动输出安卓、iPad 或 Mac 壁纸。
- 用户指定型号时优先使用该型号的原生像素尺寸。明确宽高优先于型号和档位。
- 默认输出真实编码的不透明 RGB PNG，优先使用 sRGB。用户要求透明时可保留透明通道。
- 机型及尺寸见 [presets.json](presets.json)。带 `native` 的条目为具体机型，省略档位时使用原生尺寸；通用预设默认 2K。1K、2K 为项目档位，具体机型按原生比例计算缩放尺寸。

## 苹果设备

- iPhone 支持已录入的普通、Pro、Pro Max 及 Duo 型号。Duo 内屏和外屏分别使用 `iphone-duo-inner` 和 `iphone-duo-outer`，默认各自竖屏。用户只指定 Duo 且未说明屏幕时，生成内外屏各一张，并分别构图。
- iPad 支持 mini、标准款、Air、Pro 的已录入型号。默认横屏或竖屏按需求选择，未指定时采用预设方向（iPad 为竖屏）。
- Mac 支持已录入的 MacBook Air、MacBook Pro、iMac。默认横屏。外接显示器按显示器自身分辨率导出。
- 机型预设包含 Apple 技术规格链接。未录入或型号有歧义时，查询 Apple 官方技术规格，确认具体代际、屏幕及原生像素后使用自定义宽高。无法核实时说明使用通用尺寸，勿猜测。
- 原生像素与系统缩放后的逻辑分辨率不同。旋转方向时交换宽高，保留原始比例。

## 构图与导出

1. 确定设备、屏幕、方向和目标像素。锁屏顶部保留低干扰区域供时间和日期显示；桌面底部为 Dock 留出空间，兼顾侧边图标。留白随设备和设置调整。
2. 按目标比例构图，优先直接生成接近目标比例的图。裁剪或扩展画布时保护主体，避免拉伸。
3. 保留原图；同名输出存在时使用新文件名。检查 PNG 编码、实际像素及画面裁切。放大可能损失细节，按实际情况说明。
4. 目视检查主体完整性、清晰度和留白。脚本检查无法替代视觉检查。

## 命令

在技能目录执行，Python 3 标准库即可运行。

```powershell
python scripts/wallpaper_spec.py list
python scripts/wallpaper_spec.py spec iphone
python scripts/wallpaper_spec.py spec iphone-duo-inner
python scripts/wallpaper_spec.py spec iphone-duo-outer
python scripts/wallpaper_spec.py spec ipad-pro-13-m5 --orientation landscape
python scripts/wallpaper_spec.py spec macbook-pro-14-m5
python scripts/wallpaper_spec.py spec iphone-18-pro --tier 2k
python scripts/wallpaper_spec.py check wallpaper.png --device iphone-duo-inner
python scripts/wallpaper_spec.py check wallpaper.png --width 3840 --height 2160
```

`--tier 1k|2k|native` 可覆盖默认档位，`native` 仅适用于有原生尺寸的型号。`--orientation portrait|landscape` 可调整方向。未指定目标尺寸的 `check` 只检查 PNG 结构和尺寸读取。检查失败返回非零退出码。
