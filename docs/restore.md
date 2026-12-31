# 下载、恢复和校验

[项目首页](../README.md)　/　[发布附件](https://github.com/Killuazyt/Inside-the-Walls/releases/tag/v1.0.0)　/　[English](#english)

## 只想打开三维工程

点开 [发布页](https://github.com/Killuazyt/Inside-the-Walls/releases/tag/v1.0.0)，在 Assets 中选一个带编号的 `.blend`，直接用 Blender 5.3.1 打开。每份都自带所需贴图、天空和相机。推荐先试 [希干希纳](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/01_Shiganshina.blend)。

GitHub 的 `Source code` 压缩包和 `git clone` 只取回源码、机位索引、预览及资料。**请另外保存 Release 附件**，特别是五个编号的原生工程。公开附件可直接下载。

## 按需下载

在仓库根目录运行。恢复工具只使用 Python 3.10 及以上的标准库，免安装 Blender 和 GitHub CLI。若系统使用 `python` 或 `py`，将下列命令中的 `python3` 换成该名称。

```sh
python3 tools/restore.py --list
python3 tools/restore.py --only shiganshina guide film
```

打开 `restored/index.html` 看图册，或打开 `restored/01_Shiganshina.blend`。图册里指向其他工程、4K 底片及剪辑的链接，需要取回相应附件才能使用。

| 选择 | 取回的内容 |
| --- | --- |
| `--only scenes` | 五份独立工程，共约 2.48 GB |
| `--only atlas trost` | 全域和托洛斯特，可按需组合地名 |
| `--only guide film` | 机位图册、离线地图和短片 |
| `--only edit` | `Edit.blend`、`Frames/` 和 `Sound/` |
| `--only stills` | 36 张 4K 原图 |
| `--only textures` | 供源码构建使用的 66 个材质及环境文件 |

## 恢复全套

```sh
python3 tools/restore.py
python3 tools/restore.py --verify
```

首次运行取回十个附件，约 4.98 GB。工具默认在 `downloads/` 保存附件，再在 `restored/` 写入五份工程、相册、影片、剪辑及贴图。建议为附件和展开的内容留出约 11 GB。完整解包得到 1,030 个文件，其中 964 个为成品及其校验文件，66 个位于 `work/tex/`。

- 如下载中断，使用相同参数重试。支持分段响应时会从已有的 `.part` 临时文件继续。
- `--verify` 对照仓库内的清单重读所有选中文件，不联网，也不写入文件。只恢复部分内容时请带相同的 `--only` 参数。
- 工具会保留已存在且校验通过的成品。若同名文件内容不同，会停止。请用 `--dest` 另选目录恢复，保留自己的修改。
- 已有浏览器下载的附件时，将它们按原名放入单独的文件夹。使用 `--offline` 只读取本地附件。
- `--download-only` 只保存并校验附件。可用 `--cache` 指定附件目录。

```sh
python3 tools/restore.py --offline --cache downloads --dest restored
python3 tools/restore.py --verify --dest restored
```

## 手动整理

将五个编号工程、影片放在同一目录。把 `Camera_Guide.zip`、`Stills_4K.zip` 和 `Edit_and_Frames.zip` 的内容合并到该目录。请检查 `index.html` 与 `Guide` 在同一级，`Edit.blend` 与 `Frames`、`Sound` 也在同一级。`Textures.zip` 适合解压到准备运行脚本的仓库根目录。

```text
restored/
├── 00_Atlas.blend
├── 01_Shiganshina.blend
├── 02_Trost.blend
├── 03_Stohess.blend
├── 04_Mitras.blend
├── index.html
├── 读我.txt
├── Guide/
├── Stills/
├── Inside_the_Walls.mp4
├── Edit.blend
├── Frames/
├── Sound/
└── work/
    └── tex/
```

## 三层校验

| 要检查什么 | 依据 |
| --- | --- |
| 下载后的十个附件 | [SHA256SUMS.txt](../manifests/SHA256SUMS.txt) |
| 五个工程、图册、影片、帧序列、声音、说明等 963 个文件 | [outputs.sha256](../manifests/outputs.sha256)，同图册内的 `Guide/SHA256SUMS.txt` |
| 66 个构建用文件 | [textures.sha256](../manifests/textures.sha256) |

[release.json](../manifests/release.json) 记录每个附件的字节数、摘要和所有成员的 SHA-256，包含图册里的校验文件本身。以上清单都对应此公开版本。发布时移除了保存路径等本机元数据，工程和 PNG 的文件摘要与制作机上的原始版本有差异。画面数据、贴图内容和模型参数保持一致。

## English

For a single scene, open one numbered `.blend` from the [release](https://github.com/Killuazyt/Inside-the-Walls/releases/tag/v1.0.0). No additional textures are needed. To restore everything, run these commands from a copy of the repository using Python 3.10 or newer.

```sh
python3 tools/restore.py --list
python3 tools/restore.py
python3 tools/restore.py --verify
```

The default cache is `downloads/`. Restored files go to `restored/`. Allow about 11 GB for both. Use `--only scenes` for all five native sets or `--only shiganshina guide film` for a first visit. Run verification with the same selection. Existing files are checked, and a local edit with a different hash stops the restore. Use a fresh `--dest` to keep both versions.

If the assets are already on disk, use `--offline --cache PATH`. Keep `Edit.blend` next to `Frames/` and `Sound/`. Place `Inside_the_Walls.mp4` beside `index.html` to play the film from the offline guide. The 66 additional files in `work/tex/` are only used by the procedural build.
