# Wallpaper Studio Skills

一组面向 Codex 的壁纸制作技能，覆盖屏幕规格、图片裁剪与导出、小红书文案。适合将高清图片整理为手机或电脑壁纸，并生成分享笔记。

## 技能

| 技能 | 用途 |
| --- | --- |
| [xiaohongshu-paired-wallpapers](skills/xiaohongshu-paired-wallpapers/SKILL.md) | 根据提示词生成主题一致、构图不同的手机锁屏与电脑桌面壁纸 |
| [xiaohongshu-wallpaper-preview](skills/xiaohongshu-wallpaper-preview/SKILL.md) | 使用透明模板生成锁屏、桌面、左右对比预览和笔记封面 |
| [wallpaper-output-spec](skills/wallpaper-output-spec/SKILL.md) | 管理 PNG、iPhone/iPad/Mac 机型尺寸、Duo 内外屏预设和文件校验 |
| [wallpaper-production](skills/wallpaper-production/SKILL.md) | 评估裁剪尺寸与放大倍率，规划构图、导出并检查壁纸 |
| [christmas-cat-wallpaper](skills/christmas-cat-wallpaper/SKILL.md) | 根据猫咪生活照生成三种圣诞拼贴壁纸，附成品示例 |
| [xiaohongshu-wallpaper-copy](skills/xiaohongshu-wallpaper-copy/SKILL.md) | 根据画面生成小红书标题、正文和话题标签 |

## 目录

```text
skills/
├── xiaohongshu-paired-wallpapers/             # 手机与电脑成套壁纸生成
│   └── SKILL.md
├── xiaohongshu-wallpaper-preview/              # 壁纸预览与笔记封面
│   ├── SKILL.md
│   ├── templates/
│   └── scripts/render_previews.py
├── wallpaper-output-spec/
│   ├── SKILL.md
│   ├── presets.json
│   └── scripts/wallpaper_spec.py
├── christmas-cat-wallpaper/         # 圣诞猫咪壁纸与示例
│   ├── SKILL.md
│   └── examples/
├── wallpaper-production/
│   ├── SKILL.md
│   └── scripts/crop_wallpapers.py
└── xiaohongshu-wallpaper-copy/
    └── SKILL.md
tests/
```

## 安装到项目

在 Codex 项目根目录的 `.agents/skills/` 下放置这些技能文件夹。保持它们相邻，制作技能会读取规格技能的 `presets.json`。从本仓库根目录使用 PowerShell 复制到目标项目时，可执行以下命令，将路径替换为你的项目路径。

```powershell
$target = 'C:\path\to\your-project\.agents\skills'
New-Item -ItemType Directory -Force -Path $target | Out-Null
Copy-Item -Path '.\skills\*' -Destination $target -Recurse
```

目标中已有同名技能时，先检查并备份需要保留的文件。也可以直接在当前项目中显式指定 `skills` 下的技能路径使用。

## 运行脚本

建议使用 Python 3.10 或更新版本。规格检查仅依赖标准库，裁剪工具需要 Pillow。

```powershell
python -m pip install -r requirements.txt
python skills/wallpaper-output-spec/scripts/wallpaper_spec.py list
python skills/wallpaper-production/scripts/crop_wallpapers.py source.png --analyze-only
python skills/wallpaper-production/scripts/crop_wallpapers.py source.png --output-dir wallpapers --focus 0.6,0.5
python skills/wallpaper-output-spec/scripts/wallpaper_spec.py check wallpaper.png --device iphone
python -m unittest discover -s tests
```

将 `source.png` 和 `wallpaper.png` 替换为实际文件路径。裁剪工具默认仅输出 iPhone 1440×3120 一张 PNG。使用 `--device`、`--tier`、`--orientation` 或 `--size` 调整规格，使用 `--help` 查看参数。预设的 1K/2K 是本项目的档位名称，具体尺寸以 [presets.json](skills/wallpaper-output-spec/presets.json) 为准。

## 使用示例

- 使用 xiaohongshu-paired-wallpapers，根据「奶油色日系窗边书桌」生成手机锁屏和配套电脑桌面壁纸。

- 提供猫咪生活照，使用 `christmas-cat-wallpaper` 生成三张圣诞主题壁纸。

向 Codex 提供图片并说明希望的结果，例如

- 根据 `wallpaper-production`，把这张图适配成 iPhone 壁纸，优先保留主体。
- 将这张图导出为横屏 Windows 2K 壁纸，并检查尺寸。
- 根据 `xiaohongshu-wallpaper-copy`，为成品写一份小红书标题、正文和标签。

裁剪脚本按指定中心点取景，构图需查看原图后决定。超分和 AI 扩图需要额外的图像工具，仓库未内置这些模型。放大不会恢复原始细节，生成式修改需经用户同意并检查结果。请使用有权使用的素材。



## 苹果机型预设

具体型号与 Apple 官方规格链接见 [presets.json](skills/wallpaper-output-spec/presets.json)。例如使用 `python skills/wallpaper-output-spec/scripts/wallpaper_spec.py spec iphone-duo-inner` 查询 Duo 内屏尺寸。具体型号默认原生尺寸，通用 iPhone 默认 2K。
