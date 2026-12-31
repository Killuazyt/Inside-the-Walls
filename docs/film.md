# 从城外到井底 · 26 秒

[短片 MP4](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/Inside_the_Walls.mp4)　/　[剪辑工程与帧序列](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/Edit_and_Frames.zip)　/　[剪辑 CSV](../manifests/Edit.csv)　/　[逐帧对应表](../manifests/Frames.csv)

一辆车经过的地方，路面留下两道辙。从河岸往旅店里走，面包从摊位来到餐桌。厨房里的炭火接到修造场的风箱。越过西港和商街的水面，最后从王宫穹顶向下看采光井。

## 片帧和工程帧

以下片帧与 Blender 时间线和 PNG 文件名一致，从 1 开始，区间含末帧。剪辑 CSV 的片帧计数从 0 开始。帧率为 24 fps。

| 段 | 片帧 | 来源 | 工程帧 |
| ---: | ---: | --- | ---: |
| 1 | 1–48 | [希干希纳 · 外墙与荒野](shots/01_Shiganshina.md) | 397–444 |
| 2 | 49–102 | [希干希纳 · 西岸钟楼与早市](shots/01_Shiganshina.md) | 34–87 |
| 3 | 103–138 | [希干希纳 · 铜匠巷的晾衣绳](shots/01_Shiganshina.md) | 1363–1398 |
| 4 | 139–174 | [希干希纳 · 面包摊](shots/01_Shiganshina.md) | 1843–1878 |
| 5 | 175–222 | [希干希纳 · 面包和汤](shots/01_Shiganshina.md) | 2317–2364 |
| 6 | 223–258 | [希干希纳 · 炉边的铁锅](shots/01_Shiganshina.md) | 2683–2718 |
| 7 | 259–294 | [托洛斯特 · 风箱旁的炭火](shots/02_Trost.md) | 1603–1638 |
| 8 | 295–342 | [托洛斯特 · 西港运材船](shots/02_Trost.md) | 37–84 |
| 9 | 343–390 | [史托黑斯 · 双塔下的河道](shots/03_Stohess.md) | 37–84 |
| 10 | 391–426 | [史托黑斯 · 水柱与落点](shots/03_Stohess.md) | 1963–1998 |
| 11 | 427–464 | [米特拉斯 · 王宫圆厅](shots/04_Mitras.md) | 762–799 |
| 12 | 465–496 | [米特拉斯 · 井口向下](shots/04_Mitras.md) | 2205–2236 |
| 13 | 497–534 | [米特拉斯 · 货梯升起](shots/04_Mitras.md) | 2442–2479 |
| 14 | 535–576 | [米特拉斯 · 天井下的街区](shots/04_Mitras.md) | 2800–2841 |
| 15 | 577–624 | [米特拉斯 · 暮色里的宫城](shots/04_Mitras.md) | 4357–4404 |

## 在 Blender 中重剪

将剪辑包解压到空文件夹，在原位置打开 `Edit.blend`。第 6 轨放置 15 段连续的原始图像序列。第 1 至 5 轨依次放置机械、炉火、水声、街巷和风声。播放时可以逐轨静音，按 N 查看所选片段的源路径。

帧序列是 1280 × 640 的 8 位 PNG，五个 WAV 分轨是 48 kHz、24 位立体声，另存有 16 位混音。剪辑工程采用 Standard 色彩变换，避免二次显影。影片采用较低采样。要判断建模或材质细节，请参考 [16 位静帧](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/Stills_4K.zip)。

例如影片第 49 帧取自希干希纳工程的第 34 帧。重新拍摄时打开相应工程，定位该帧，渲染到单独的目录，再把新的镜头导入剪辑副本。

[返回项目首页](../README.md)
