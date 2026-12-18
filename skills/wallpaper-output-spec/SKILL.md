---
name: wallpaper-output-spec
description: Define and verify PNG wallpaper output dimensions for Android phones, iPhones, Android tablets, iPads, Windows PCs and Macs. Use when generating, exporting or checking wallpaper files and their device presets.
---

# 壁纸输出规格

## 默认行为

- 输出格式为 PNG，使用真实 PNG 编码，扩展名为 `.png`。
- 未指定机型时，分别输出安卓手机和 iPhone 手机壁纸各一张。
- 未指定分辨率时使用 2K 预设。允许用户指定 1K、2K 或任意明确的宽高像素值。
- 机型预设和尺寸以 [presets.json](presets.json) 为准。2K 是本技能的档位名称，各设备按比例设定尺寸，并非所有设备共用同一像素尺寸。
- 用户给出具体设备型号及原生屏幕像素时，优先采用该尺寸。仅给出型号且无法确认尺寸时，查询可靠的设备规格或明确说明使用通用预设。

## 设备与方向

- 支持安卓手机、iPhone、安卓平板、iPad、Windows 电脑和 Mac 电脑。
- 手机默认竖屏，平板和电脑默认横屏。用户可指定方向。自定义宽高按用户给出的顺序使用。
- 默认平板为通用比例，具体设备可通过自定义尺寸覆盖。多机型请求分别输出对应文件。

## 生成与导出

1. 确定机型、方向、档位和最终像素尺寸。明确宽高优先于档位预设。
2. 按目标宽高比构图。主体避开边缘，为手机状态栏、时钟、底部手势区域和平板或电脑图标留出合理空间。具体布局服从用户要求。
3. 优先直接生成目标尺寸。需要调整时保持比例，必要时裁切或扩展画布；避免拉伸主体。若源图分辨率不足，适当提示放大可能损失细节。
4. 默认导出不透明、适合屏幕显示的 RGB PNG，优先使用 sRGB。用户要求透明背景时可保留透明通道。
5. 使用清晰文件名，例如 `android-phone_2k_1440x3200.png`。同名文件已存在时保留原文件并使用不同名称，除非用户允许覆盖。
6. 检查实际编码和像素尺寸，确认与目标一致。目视检查裁切、拉伸和明显瑕疵。未能检查时如实说明。

## 检查工具

使用 Python 3，无需第三方依赖。以下命令在本技能目录执行。

```powershell
python scripts/wallpaper_spec.py list
python scripts/wallpaper_spec.py spec android-phone --tier 2k
python scripts/wallpaper_spec.py spec windows --width 3840 --height 2160
python scripts/wallpaper_spec.py check wallpaper.png --width 1440 --height 3200
```

`spec` 和 `check` 支持 `--tier 1k|2k` 及 `--orientation portrait|landscape`。`check` 可用 `--device` 选择预设；未指定设备或宽高时仅检查 PNG 文件结构。检查失败返回非零退出码。工具检查 PNG 结构和尺寸，不替代视觉检查。
