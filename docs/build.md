# 从源码重建城市

[回到首页](../README.md)　/　[直接下载原生工程](https://github.com/Killuazyt/Inside-the-Walls/releases/tag/v1.0.0)　/　[English](#english)

只想拍摄、改模型或调整相机时，直接打开 Release 里的编号工程即可。下面的步骤适合重新划分街区、修改生成规则、批量建模，以及检查生成结果。

## 准备

本版以 **Blender 5.3.1、Blender 内置 Python 3.13、Shapely 2.2.0、Pillow 13.0.0** 验证。命令均从仓库根目录执行。Blender 已有 NumPy，使用 `--no-deps` 避免装入另一份。其余依赖只安装在本项目的 `work/vendor/`。

先取得 [Textures.zip](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/Textures.zip)。恢复工具按清单核对 66 个文件，并将其写入 `work/tex/`。

```sh
python3 tools/restore.py --only textures --dest .
```

或将已下载的 ZIP 直接在仓库根目录展开。手动解压后，运行 `python3 tools/restore.py --only textures --dest . --verify` 检查文件。若下载了成品工程，也可以另存到 `restored/`，和新构建的 `outputs/` 分开。

### macOS

```sh
BPY="/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13"
"$BPY" -m pip install --only-binary=:all: --no-deps -r requirements.txt --target work/vendor
python3 tools/build.py Shiganshina --compare
```

### Windows PowerShell

```powershell
$env:BLENDER = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
$Bpy = 'C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe'
& $Bpy -m pip install --only-binary=:all: --no-deps -r requirements.txt --target work/vendor
py tools/build.py Shiganshina --compare
```

### Linux

将下列两个变量改为本机解压的 Blender 路径和相应的 Python 解释器。

```sh
export BLENDER="$HOME/blender-5.3.1-linux-x64/blender"
BPY="$HOME/blender-5.3.1-linux-x64/5.3/python/bin/python3.13"
"$BPY" -m pip install --only-binary=:all: --no-deps -r requirements.txt --target work/vendor
python3 tools/build.py Shiganshina --compare
```

如果内置解释器没有 pip，可先运行 `"$BPY" -m ensurepip --user`，或使用同版本、同处理器架构的独立 Python 安装到相同目录。Windows 和 Linux 命令给出了路径示例。本次实际测试使用 macOS。

## 生成与回读

示例命令生成 `outputs/01_Shiganshina.blend`，打包贴图，关闭 Blender，再启动独立的 Blender 进程检查结果。脚本会保留已存在的工程。选择一个空目录批量建模，全程逐个运行，减少峰值内存占用。

```sh
python3 tools/build.py all --folder rebuild --compare
python3 tools/build.py all --folder rebuild --check-only --compare
```

可将 `all` 换成 `Atlas`、`Shiganshina`、`Trost`、`Stohess` 或 `Mitras`，也可以一次指定多个。找不到可执行文件时，传入 `--blender /path/to/blender`。`--check-only` 只打开并检查已保存的场景。生成器生成的文件与分发版在路径、压缩、保存时间等方面会有差异，`--compare` 检查结构统计，不要求文件摘要相同。修改设计后可省略 `--compare`。

| 工程 | 物件 | 机位 | 独立网格的三角面 | 计入复用物件后的三角面 |
| --- | ---: | ---: | ---: | ---: |
| Atlas | 1,568 | 21 | 14,238,662 | 19,055,675 |
| Shiganshina | 16,545 | 31 | 9,805,556 | 40,396,835 |
| Trost | 16,940 | 28 | 9,104,472 | 41,159,136 |
| Stohess | 16,842 | 25 | 10,536,296 | 42,007,662 |
| Mitras | 14,824 | 37 | 13,224,069 | 45,882,074 |

基准报告在 [work/reports](../work/reports)。这些是保存后重新打开的场景网格统计。运行检查所产生的新报告在 `work/checks/`。如果变更了门机、井道或镜头，建议复查 [check_release.py](../work/check_release.py) 与 [verify_gate.py](../work/verify_gate.py) 中对应的设计参数。

## 修改生成规则

| 要改动的内容 | 入口 |
| --- | --- |
| 总装、时间线、相机和天气 | [build.py](../work/build.py) · [director.py](../work/director.py) · [reels.py](../work/reels.py) · [weather.py](../work/weather.py) |
| 三重墙域、地形、十二座城 | [rings.py](../work/rings.py) · [atlas_land.py](../work/atlas_land.py) · [atlas_town.py](../work/atlas_town.py) |
| 城墙、内区门机、河道 | [walls.py](../work/walls.py) · [inner_walls.py](../work/inner_walls.py) · [canal.py](../work/canal.py) · [inner_water.py](../work/inner_water.py) |
| 住宅、摊位、旅店 | [houses.py](../work/houses.py) · [life.py](../work/life.py) · [inn.py](../work/inn.py) |
| 内城街坊与王都 | [urban.py](../work/urban.py) · [sina_arch.py](../work/sina_arch.py) · [court.py](../work/court.py) |
| 天井、升降机、地下住区 | [mineshaft.py](../work/mineshaft.py) · [hoist.py](../work/hoist.py) · [tenements.py](../work/tenements.py) |
| 材质、动态和近景 | [materials.py](../work/materials.py) · [effects.py](../work/effects.py) · [touches.py](../work/touches.py) |

全域建筑简模和米制街景共享相应城区的平面数据。`plan.json`、`Trost.json`、`Stohess.json`、`Mitras.json`、`Underground.json` 和九份 `Region_*.json` 已随仓库保存，正常构建不需重新划分地块。若想修改规划，请在另一份源码副本中使用 `layout.py`、`inner_plan.py`、`royal_plan.py`、`low_plan.py` 及 `provinces.py`。这些脚本会写入新的地块文件。改变街区之后，还要核对固定门址、沿街道具和摄影机路线。

## 单独渲染

可在 Blender 中跳到任意帧并按 `F12`。以下命令从希干希纳的第 1 镜和第 19 镜各渲染一张低采样校样，文件写入 `work/film/01_Shiganshina/`。如未把 Blender 加到 PATH，请改用实际程序路径。

```sh
blender -b --factory-startup --disable-autoexec outputs/01_Shiganshina.blend --python-exit-code 1 -P work/film.py -- 1,19 --still --width 1280 --samples 12 --cpu
```

`--cpu` 可跨平台使用。`film.py` 默认使用 Apple Metal。若要使用其他 GPU，可在 Blender 的 Cycles 设置中选择本机设备并直接渲染。

## English

The numbered release files work without Python setup. To rebuild them, run `python3 tools/restore.py --only textures --dest .` from the repository root. Install the two pinned requirements into `work/vendor` with the Python interpreter bundled with Blender 5.3.1. The platform examples above show the commands. The build and reopen checks were tested on macOS.

Run `python3 tools/build.py all --folder rebuild --compare` for all five sets, or substitute a single district name for `all`. Existing outputs are protected. Use `--check-only` to inspect files already in a folder. The comparison checks scene structure, camera counts, packed images and geometry statistics. Exact binary hashes apply to downloaded Release files only.
