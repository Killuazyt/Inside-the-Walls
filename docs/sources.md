# 研究与素材说明

[项目首页](../README.md)　/　[拍摄手册](cameras.md)　/　[作者清单](../manifests/PolyHaven.csv)

## 原作中的空间关系

参照《进击的巨人》中三重墙、突出区、护城门与中央王都的位置关系，核对建筑研究中整理的墙距、附城、军营和王宫材料。可参看巴利亚多利德大学的[建筑研究，图 21、23、24、31、33、47 至 50](https://uvadoc.uva.es/bitstream/handle/10324/78289/TFG-A-412.pdf?isAllowed=y&sequence=1)及[阿尔卡拉大学的图解研究](https://ebuah.uah.es/dspace/bitstream/handle/10017/62345/TFG_Gil_Alcon_2024.pdf?isAllowed=y&sequence=1#page=86)。

史托黑斯的地面街市与下行通道同时保留。王都下方另建地下街，靠采光井与地上相连。两者有各自的空间和用途。相关资料见[动画第一季第 23 话](https://www.shingeki.tv/season1/story/episode_23.php)、[讲谈社平台刊载的史托黑斯剧情解读](https://pocket.shonenmagazine.com/article/entry/20190209_shingeki)及[《无悔的选择》出版介绍](https://kodansha.us/series/attack-on-titan-no-regrets/)。

时间设在 845 年的破墙事件之前。三墙的半径、墙高与突出区方位约束了地理模型。街巷、边远附城、宅地和地形采用独立设计。城墙的工作构件、地下井位和宫殿内部属于建模推演。

## 从古城街巷到日用器物

外城从城门与集市间的主路长出地块，靠近河岸的屋子给卸货和后院留出空隙。街廓、山墙、木骨架与皮匠作坊的参照来自[讷德林根城图](https://www.noerdlingen.de/fileadmin/noerdlingen/prospekte/pdf/2022-07-04_noe-stadtplan-block_fremdsprachig.pdf#page=2)、[巴伐利亚文保清单](https://www.geodaten.bayern.de/denkmal_static_data/externe_denkmalliste/pdf/denkmalliste_merge_779194.pdf#page=52)及[老制革屋修复记录](https://www.hypo-kulturstiftung.de/denkmalpreistraeger/kulturstiftung/preistraeger/details/ehem-gerberhaus/)。

装卸和买卖的线索来自[纽伦堡主市场档案](https://stadtarchive-metropolregion-nuernberg.de/der-nuernberger-hauptmarkt/)、[乌尔姆河船档案](https://stadtarchiv.ulm.de/-/media/archiv/downloads/ugin/wasser/zillendampfschifffahrt.pdf)、[芬斯特劳铁匠铺](https://www.freilichtmuseum.de/angebote/finsterau/die-schmiede/)、[图宾根城市石泉](https://www.tuebingen.de/Dateien/Broschuere_Kunstpfad_2025_I_mL.pdf)和[维也纳市场影像](https://sammlung.wienmuseum.at/en/object/617688-naschmarkt/)。

内城的粗面石砌底层、庭院和门廊参考[美第奇宫的建筑记录](https://mediateca.palazzomediciriccardi.it/works_and_environment/larchitettura-di-palazzo-medici/)。马车和店外家具参照[科学博物馆的四轮客车](https://collection.sciencemuseumgroup.org.uk/objects/co25442/prototype-of-the-brougham-carriage)和[弯木椅工艺史](https://www.thonet.de/de/unternehmen/geschichte)。

湖上堡垒考虑水岸与城门之间的高差，参考[英格兰历史建筑名录](https://historicengland.org.uk/listing/the-list/list-entry/1013554)、[西庸城堡](https://www.chillon.ch/en/highlights/)和[西尔米奥内的水上城堡](https://museilombardia.cultura.gov.it/en/museums/rocca-scaligera-di-sirmione/)。地下拱道的尺度与层次参考[纽伦堡城堡山下的岩窟](https://museums.nuernberg.de/world-war-art-bunker/in-the-rock-under-castle-hill/)。

## 模型与摄影

建筑、道路、河岸、地形、车辆、植物和器物由本项目的 Blender Python 脚本生成。图册中的示意图仅用于定位。预览、静帧和短片均由三维场景拍摄。采光使用太阳、天空及场景内灯具。

短片有五组为本项目制作的环境声。水面、街道、机械、炉火和风声可以在剪辑工程中分轨调整。没有加入影视对白、主题曲、配乐或原作片段。

## 扫描材质与环境光

二十套表面材质和五套纯天空环境取自 [Poly Haven](https://polyhaven.com/license)，采用 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)。[逐项作者表](../manifests/PolyHaven.csv) 列出 63 个内嵌文件的来源。几个场景共用的文件在清单中只计一次。

从源码重建道路时额外用到三张 1K 位移图，分别对应 [Brown Mud Dry](https://polyhaven.com/a/brown_mud_dry)、[Cobblestone Floor 001](https://polyhaven.com/a/cobblestone_floor_001) 和 [Cobblestone Floor 03](https://polyhaven.com/a/cobblestone_floor_03)。这些位移已经转为实际路面网格。全部 66 个构建文件列在 [贴图校验清单](../manifests/textures.sha256)。

## 作品与许可

本项目为非官方独立创作，与原作出版方和动画制作方无隶属关系。作品名称和原作设定归各自权利人。上面的 CC0 声明仅适用于所列的 Poly Haven 素材。仓库没有为其他内容另行指定通用许可。

项目展示与版本发布方式参考 [Edinburgh Through the Lens](https://github.com/w1379/Edinburgh-Through-the-Lens)。这里列出的外部文献和参考项目保留各自的权利。
