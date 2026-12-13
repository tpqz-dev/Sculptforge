# RenderLess — short user manual

**What it does.** RenderLess renders a mesh with a **headless Blender** and opens the PNG in your default image viewer. It renders the mesh file you pick, or — when no file is chosen — the **active Part** of the current document, exported on the fly. Nothing is drawn in the SculptForge viewport: Blender runs in the background, framed on its own camera and lights.

**Prerequisites.** SculptForge 0.13.8+ with **Enable Python scripts** on (Preferences > Scripts), and a **Blender 5.x** folder holding `blender.exe` — the script defaults to `E:\Blender\versionlauncher\stable\blender-5.3.1-stable.6dba84d904e6`. The script lives in your Scripts folder (`E:\localsculpt\Scripts\RenderLess.py`); it is listed under **File > Script**. The optional [blenderless](https://github.com/oqton/blenderless) path is only used when that package is installed in `%LOCALAPPDATA%\RenderLess\libs`.

## Basic workflow

1. Set the Blender folder once: **Choose Blender** (it is remembered). **Check Blender** prints the version it answers.
2. Either pick a file with **Choose mesh file** (the line above the button then reads `Mesh: <file>`), or press **Clear mesh file** to go back to the Part you are working on (`Mesh: (active Part)`).
3. Adjust **Resolution**, **Samples**, **Azimuth**, **Elevation**, **Roll**, and tick **Quick render** for a fast preview.
4. Press **Render with Blender**. The console prints the PNG path, the time it took and which renderer ran (`builtin` or `blenderless`); the image opens by itself.
5. **Open last render** reopens that PNG, or the renders folder when nothing was rendered yet.

## Panel controls

| Control | Meaning |
|---|---|
| Choose Blender | Folder picker; must hold `blender.exe`. Saved to `renderless.json`. |
| Check Blender | Runs `blender.exe --version` and prints the first line. |
| Choose mesh file | File picker: `.obj`, `.stl`, `.ply`, `.fbx`, `.glb`, `.gltf`. The chosen file is shown above the button and used by the next render. |
| Clear mesh file | Forgets the chosen file: renders go back to the active Part. |
| Resolution (square) | Output size in pixels, **256 – 4096**, default **1024**. |
| Samples | Render samples, **1 – 512**, default **64**. |
| Azimuth | Camera angle around the model, **0 – 360°**, default **45**. |
| Elevation | Camera height above the horizon, **-90 – 90°**, default **25**. |
| Roll (theta) | Camera roll around its own axis, **0 – 360°**, default **0**. |
| Quick render (EEVEE) | Use EEVEE instead of Cycles: seconds instead of tens of seconds, softer result. |
| Render with Blender | Runs the render and opens the PNG. |
| Open last render | Opens the last PNG, or the renders folder. |

## Where the files go

- PNGs land in `C:\Users\<you>\Pictures\RenderLess`, named `<mesh>_<YYYYmmdd_HHMMSS>.png` — the mesh name, or the Part name for an active-Part render. The folder is created on the first render.
- **BLENDER**, **RESOLUTION**, **SAMPLES**, **AZIMUTH**, **ELEVATION**, **THETA**, **QUICK** and **OUTPUT** sit at the top of the script; edit them there and reload to change the defaults.
- The Blender folder is the only setting written to disk, in `%APPDATA%\SculptForge\SculptForge\renderless.json`.

## How the render runs

- The script writes a small **driver** to a temporary folder, then runs `blender.exe --background --factory-startup --python driver -- payload.json`. The driver reads its payload (mesh, output path, status path, settings) after the `--` separator and writes a JSON status (`ok`, `out`, `mode` or `error`) the script reads back.
- **Factory startup** means your Blender preferences, add-ons and startup file are ignored: the render is reproducible and nothing of yours is touched.
- **`mode=builtin`** (the default) builds the scene itself: empty factory scene, mesh import, centred on the origin and scaled to a unit box, an orthographic camera 4 m away at the chosen angles with `ortho_scale = 1.35`, three disk area lights (380/150/90 W), a dark grey world, then Cycles on CPU with adaptive sampling and denoising. **Quick render** tries `BLENDER_EEVEE_NEXT`, then `BLENDER_EEVEE`, then Workbench.
- **`mode=blenderless`** is used only when the [blenderless](https://github.com/oqton/blenderless) package is importable from `%LOCALAPPDATA%\RenderLess\libs`; it renders with that project's own camera, lights and materials. If it raises, the traceback is printed and the render falls back to `builtin`, so a broken install never costs you the image.
- A mesh with no material gets a neutral grey **clay** material, so the silhouette reads instead of showing Blender's default white.
- Import operators follow the extension: `wm.obj_import`, `wm.stl_import`, `wm.ply_import`, `import_scene.fbx`, `import_scene.gltf`.

## Active-Part renders

- An empty mesh field exports the **active Part alone** as OBJ through the app's own `save_obj` command — the other Parts are hidden for the export and their visibility is restored afterwards.
- The exported file is temporary; it is deleted with the driver folder when the render ends.
- If the scene has no Part and no file is chosen, the script says so and returns `None`; nothing is launched.

## Notes

- **Blender is never asked to save anything**; it only reads the mesh and writes one PNG. `--factory-startup` keeps your own Blender session out of it.
- **One render at a time, blocking.** The script waits for Blender, so the app is unresponsive to further script calls until the render ends; a heavy mesh on Cycles can take minutes. The hard limit is **TIMEOUT** (1800 s), after which the script gives up and prints it.
- From the Python console: `render()`, `render("model.stl", resolution=2048, samples=128, quick=True)`, `render(azimuth=90, elevation=0, theta=15)`. It returns the PNG path or `None`.
- The panel buttons read the sliders each time you press, so changing a value and pressing again is enough — no reload needed.
- The panel has no text field: the chosen mesh is kept in the script's `_mesh` global and shown as a label (`Mesh: <file>`), redrawn by re-declaring the panel after a pick. It lives for the session only — it is not written to `renderless.json`, so a restart starts on the active Part.

## Troubleshooting

- *"blender.exe not found"* — the remembered folder has no `blender.exe`. Press **Choose Blender** and pick the folder that actually contains it.
- *"cannot start Blender"* — the path exists but the executable refuses to run (permissions, a moved install). **Check Blender** shows whether it answers at all.
- *"the render failed"* followed by lines — the last lines of Blender's own traceback (missing `trimesh` on the blenderless path, an unreadable mesh, a bad extension). The full traceback is in the temporary folder's status JSON; the script prints the tail so the common causes are visible.
- *"no image written"* — Blender exited cleanly but wrote nothing; usually a wrong output path or a render cancelled from inside the driver.
- *"Blender did not finish in 1800 s"* — lower **Resolution** and **Samples**, or tick **Quick render**.
- *A white or grey image* — the mesh has no material and the lights are facing away. Turn **Azimuth** to the other side, or raise **Elevation**.
- *The model is tiny or clipped* — it was framed by its bounding box, so a stray vertex far from the body stretches the fit. Clean the mesh, or render the Part rather than the whole file.
- **Testing note.** Verified with the stub-`sculptforge` harness (quick EEVEE 384 px / 16 samples in 3.1 s, Cycles 512 px / 48 samples in 5.9 s, both `mode=builtin`) and inside the real app via `--ui-test`: the panel shows *Headless Blender render*, *Blender: 5.3.1* and the render folder, and an active-Part render wrote `Sphere_20261213_084723.png` in 2.1 s. A full render from the window with the image viewer opening is the last thing to try by hand.
