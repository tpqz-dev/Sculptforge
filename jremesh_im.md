# JRemesh IM - short user manual

**What it does.** JRemesh IM quad remeshes the active Part with
[Instant Meshes](https://github.com/wjakob/instant-meshes). The Part is exported
as OBJ, remeshed by the executable in batch mode, and imported back as a new
Part named `<name>_IM`; the source is hidden and the result is selected.

**Prerequisites.** SculptForge 0.13.8+ with **Enable Python scripts** on
(Preferences > Scripts), and the Instant Meshes application
(`Instant Meshes.exe`). The script lives in your Scripts folder
(`E:\localsculpt\Scripts\jremesh_im.py`); it is listed under **File > Script**.

## Basic workflow

1. Select the Part to retopologise (it becomes the active Part).
2. Open the **JRemesh IM** panel (My Panel) or press **Remesh with Instant
   Meshes** on the top shelf.
3. Set the vertex count and the options, then press the button.

The script prints its progress in the console (export, command line, triangle
counts). The temporary OBJ files are deleted afterwards.

## Panel controls

| Control | Meaning |
|---|---|
| Choose Instant Meshes | Pick `Instant Meshes.exe`; the path is remembered in `%APPDATA%\SculptForge\SculptForge\jremesh_im.json`. |
| Check Instant Meshes | Runs the executable with `--help` and prints the first line, to confirm the path works. |
| Vertices | Desired vertex count of the output mesh (10-200000). |
| Crease degrees | Dihedral angle threshold for creases (0 = off). |
| Smooth iterations | Smoothing and ray-tracing reprojection steps (0-10). |
| Deterministic (slower) | `-d`: prefer the slower deterministic algorithms. |
| Tri/quad dominant | `-D`: tri/quad dominant mesh instead of a pure quad mesh. |
| Intrinsic | `-i`: intrinsic mode. |
| Align to boundaries | `-b`: align to the boundaries of an open mesh. |
| Fill holes before the remesh | Caps the open boundaries with **Fill Holes** before exporting. |
| Hide the source Part | Hides the original once the result exists. |
| Shade smooth | Shades the result smooth (off keeps it faceted). |

## Notes

- Instant Meshes rounds the requested vertex count up to its internal grid: on a
  simple sphere, 300 asked gives about 1250 vertices and 4000 about 32 000
  triangles. This is the tool's own behaviour, not a panel setting.
- The Part is exported at the current subdivision level, with its sculpt layers
  baked in. Layers, mask and vertex paint are not carried over to the result.
- If the scene was opened from a millimetre file (an STL), the OBJ numbers are
  in millimetres; the script detects it and imports the result with the matching
  unit, so the new Part keeps the source's size.
- Instant Meshes places its vertices slightly inside the source surface (about
  1.7 % of the radius on a sphere, whatever the input scale). On a perfectly
  round shape the default material's cavity shading shows this as faint
  patches. It is the tool's own approximation, not a shading or normal problem;
  a light **Deform > Smooth** (or a few Relax strokes) on the result evens it
  out. Raising **Smooth iterations** above 2 does not remove it.
- The whole run is one undo step.

## Command line used

```
Instant Meshes.exe -v <vertices> -c <crease> -S <smooth> [-d] [-D] [-i] [-b] -o <output.obj> <input.obj>
```
