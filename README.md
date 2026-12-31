# 高墙之内 · Inside the Walls

[English](README.en.md)　/　[下载工程与短片](https://github.com/Killuazyt/Inside-the-Walls/releases/tag/v1.0.0)　/　[沿街选镜](docs/cameras.md)　/　[恢复与校验](docs/restore.md)

![希干希纳，钟楼脚下的早市与运河](previews/01-01.jpg)

**845 年，玛利亚之墙仍然完好。** 顺着驳船上的视线越过桥洞，可以看见北门。向东穿过市集，走进旅店，早餐还放在窗边。石泉仍在窗外，街道和河岸就在身后。

这是一组根据《进击的巨人》空间设定独立搭建的三维场景。街上没有人物。屋顶的炊烟、吊桥下的船、铺开的报纸和炉膛里的余火留下了活动痕迹。五个工程都可以移动摄影机、调整物件，在新角度重新渲染。

**Blender 5.3.1 · Cycles · 24 fps**　｜　**142 个镜头**　｜　**36 张 4K 原图**　｜　**26 秒移镜短片**

## 从哪儿开始

直接下载 [希干希纳工程](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/01_Shiganshina.blend)，在 Blender 中打开，按 `F12` 拍摄第一帧。跳到第 `2161` 帧，视点会移到临街旅店的餐桌旁。想先看成片，可以下载 [MP4 短片](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/Inside_the_Walls.mp4) 或 [离线图册](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/Camera_Guide.zip)。

| 工程下载 | 镜头 | 尺度 | 取景范围 |
| --- | ---: | --- | --- |
| [00 · 三墙全域](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/00_Atlas.blend) | 21 | 千米 | 三道高墙、十二个突出城区、农田与中央王都 |
| [01 · 希干希纳](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/01_Shiganshina.blend) | 31 | 米 | 河岸、桥梁、城门、市集和旅店 |
| [02 · 托洛斯特](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/02_Trost.blend) | 28 | 米 | 西港、军营、锻造炉和修造场 |
| [03 · 史托黑斯](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/03_Stohess.blend) | 25 | 米 | 东区河道、府前广场、花市和地下石廊 |
| [04 · 米特拉斯](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/04_Mitras.blend) | 37 | 米 | 王宫、湖堡、货梯、采光井与地下街 |

五份 `.blend` 都已内嵌各自的贴图和天空，可分别打开。每次打开一个工程可以降低内存占用。普通 Git 克隆和 GitHub 的源码压缩包只含脚本、资料和预览，原生工程及完整影片请从 [Releases](https://github.com/Killuazyt/Inside-the-Walls/releases/tag/v1.0.0) 下载。可直接下载，无需登录或安装 Git LFS。

| 运河上的驳船 · 第 601 帧 | 旅店窗边 · 第 2161 帧 |
| --- | --- |
| ![驳船望向内门](previews/01-06.jpg) | ![早餐桌与窗外的石泉](previews/01-19.jpg) |
| 托洛斯特 · 西港 | 托洛斯特 · 打烊后的炉火 |
| ![西港运材船](previews/02-01.jpg) | ![夜里的锻造炉](previews/02-22.jpg) |
| 史托黑斯 · 浑天仪喷泉 | 史托黑斯 · 报纸、眼镜与茶 |
| ![塔楼下的喷泉](previews/03-16.jpg) | ![商街桌面](previews/03-12.jpg) |
| 米特拉斯 · 王宫圆厅 | 米特拉斯 · 天井下的街区 |
| ![宫殿穹顶](previews/04-07.jpg) | ![地下街中的货梯和井口](previews/04-24.jpg) |

## 拍摄、剪辑和重建

- [镜头路线与坐标](docs/cameras.md)　从全域切换到街边，比较同一地点的晨昏。完整参数见 [机位表](manifests/Cameras.csv)。
- [4K 静帧](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/Stills_4K.zip)　36 张 16 位 RGB PNG。全域为 3840 × 2400，街景为 3840 × 1920。
- [短片剪辑工程](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/Edit_and_Frames.zip)　15 段镜头、624 帧原始画面、五条环境声分轨和混音。解压后保持 `Edit.blend`、`Frames` 和 `Sound` 在一起，详见 [剪辑表](manifests/Edit.csv)。
- [恢复与校验](docs/restore.md)　按需取回一座城，或恢复全部文件并核对 SHA-256。
- [从源码建模](docs/build.md)　用 [建模脚本](work/build.py)、地块数据和 [贴图包](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/Textures.zip) 重新生成场景。直接打开原生工程无需安装 Python 依赖。

![米特拉斯，暮色里的宫城](previews/04-37.jpg)

## 范围与出处

按半径 480、380、250 千米分布三道墙。全域保存地理关系，用简模表现建筑。四座城的米制场景用于近距离摄影。选定的旅店、作坊、圆厅和地下空间可以进入，外围住宅以外壳为主。街坊、地形和原作未公布的尺寸属于设计推演。

本项目属于非官方独立创作。参阅 [研究与素材说明](docs/sources.md) 及 [Poly Haven 作者和许可清单](manifests/PolyHaven.csv)。仓库的双语导览和影片发布方式参考了 [Edinburgh Through the Lens](https://github.com/w1379/Edinburgh-Through-the-Lens)。
