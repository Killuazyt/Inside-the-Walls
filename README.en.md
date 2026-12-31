# Inside the Walls

[简体中文](README.md)　/　[Download Blender files](https://github.com/Killuazyt/Inside-the-Walls/releases/tag/v1.0.0)　/　[Shot index](docs/cameras.md)　/　[Restore and verify](docs/restore.md#english)

![Morning on the west bank of Shiganshina](previews/01-01.jpg)

**Year 845. Wall Maria is still intact.** Look north from a barge and the gate comes into view beyond the bridge. Follow the street through the market into the inn. On the table there is bread, a bowl and a candle. Through the open window, the stone fountain is still there.

This is an independent Blender reconstruction inspired by the walled settlements of *Attack on Titan*. There are no people. The bellows by the forge, smoke above the roofs and a pair of glasses left on a newspaper suggest a town in use. Streets, selected interiors and rooftop views share the same three-dimensional sets.

**Blender 5.3.1 · Cycles · 24 fps**　｜　**Five scenes · 142 shots · 36 4K stills**

[Watch the 26-second film by downloading the MP4](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/Inside_the_Walls.mp4) or open [Shiganshina](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/01_Shiganshina.blend) in Blender. Frame `1` overlooks the morning market. Enter `2161` to sit at the window of the inn. At `2881` the lamps are on along the same stretch of canal.

| Download | Shots | Scale | Locations |
| --- | ---: | --- | --- |
| [00 · Atlas](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/00_Atlas.blend) | 21 | km | Three walls, twelve projecting districts, the capital and farmland |
| [01 · Shiganshina](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/01_Shiganshina.blend) | 31 | m | Canal, bridges, market, inn and wall-top batteries |
| [02 · Trost](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/02_Trost.blend) | 28 | m | Western port, gatehouse, barracks and smithy |
| [03 · Stohess](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/03_Stohess.blend) | 25 | m | Riverside shops, flower stalls, civic square and vaults |
| [04 · Mitras](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/04_Mitras.blend) | 37 | m | Palace, lake fort, light wells, hoist and underground streets |

All five numbered projects have their images and skies packed inside. Open one at a time to limit memory use. Use Numpad `0` to leave camera view and `F12` to render. The timeline switches the sun, sky and exposure with the camera. There are 141 moving shots and one fixed overhead view. Eight pairs revisit the same starting position at different times of day.

| From the barge | Breakfast at the inn |
| --- | --- |
| ![The northern gate, framed by the canal](previews/01-06.jpg) | ![An open window looking onto the market](previews/01-19.jpg) |
| Trost at the quayside | Last embers in the smithy |
| ![The western port](previews/02-01.jpg) | ![The forge at dusk](previews/02-22.jpg) |
| The armillary fountain in Stohess | A table beside the street |
| ![Armillary sphere above the basin](previews/03-16.jpg) | ![Spectacles, newspaper and tea](previews/03-12.jpg) |
| Palace rotunda | Under the city |
| ![Inside the rotunda](previews/04-07.jpg) | ![The lift and the light well](previews/04-24.jpg) |

## Files and workflow

- [Releases](https://github.com/Killuazyt/Inside-the-Walls/releases/tag/v1.0.0) holds the large files. Git and the source archives contain the scene generators, plans, previews and manifests. No Git LFS setup is required.
- [Offline camera guide](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/Camera_Guide.zip) contains the Chinese-language map and all 142 camera views. Extract it and open `index.html`. For playback, put the MP4 beside the page.
- [Still negatives](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/Stills_4K.zip) include 36 16-bit RGB PNGs. The Atlas uses 3840 × 2400. The four urban sets use 3840 × 1920.
- [Editable film](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/Edit_and_Frames.zip) includes `Edit.blend`, 624 PNG frames and six WAV files. Keep the `Frames` and `Sound` folders beside the edit. See the [cut list](manifests/Edit.csv).
- [Build notes](docs/build.md#english) explain how to use [the source](work/build.py) and the [texture bundle](https://github.com/Killuazyt/Inside-the-Walls/releases/download/v1.0.0/Textures.zip) to generate the sets. Python dependencies apply only to the scripts.
- [Restoration](docs/restore.md#english) covers the download tool, individual files and SHA-256 checks.

![The palace and the streets of Mitras at dusk](previews/04-37.jpg)

## Scope and credit

The Atlas preserves wall radii of 480, 380 and 250 km. Its buildings are simplified. Four separate metre-scale scenes retain close detail where it matters at street level. The inn, workshops, palace hall and parts of the underground city can be entered. Most perimeter houses are exterior models. Unspecified geography, plot boundaries and dimensions are design interpretations.

This is an unofficial fan project. See the [reference notes](docs/sources.md) and [Poly Haven asset credits](manifests/PolyHaven.csv). The bilingual presentation and film distribution draw on [Edinburgh Through the Lens](https://github.com/w1379/Edinburgh-Through-the-Lens).
