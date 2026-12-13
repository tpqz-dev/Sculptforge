# SPDX-FileCopyrightText: 2026
# SPDX-License-Identifier: CC0-1.0
#
# Written in 2026. To the extent possible under law, the author(s) have dedicated
# all copyright and related and neighboring rights to this software to the public
# domain worldwide. This software is distributed without any warranty.
# You should have received a copy of the CC0 Public Domain Dedication along with this software.
# If not, see <http://creativecommons.org/publicdomain/zero/1.0/>.

import ctypes
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from ctypes import wintypes
from datetime import datetime

import sculptforge as sf

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
# Blender's folder (the one that holds blender.exe), until the panel says otherwise.
BLENDER = r"E:\Blender\versionlauncher\stable\blender-5.3.1-stable.6dba84d904e6"

# Default render settings.
RESOLUTION = 1024
SAMPLES = 64
AZIMUTH = 45
ELEVATION = 25
THETA = 0
QUICK = False

# Where the PNG files land.
OUTPUT = os.path.join(os.path.expanduser("~"), "Pictures", "RenderLess")

# Blender may take a while on a heavy mesh.
TIMEOUT = 1800

SETTINGS = os.path.join(os.environ.get("APPDATA") or tempfile.gettempdir(),
                        "SculptForge", "SculptForge", "renderless.json")

MESH_FILTER = ("Meshes (*.obj;*.stl;*.ply;*.fbx;*.glb;*.gltf)\0"
               "*.obj;*.stl;*.ply;*.fbx;*.glb;*.gltf\0"
               "All files (*.*)\0*.*\0\0")

_last = ""

# The mesh file chosen from the panel; empty means "render the active Part".
_mesh = ""


def _load_settings():
    """Read the remembered Blender folder."""
    global BLENDER
    try:
        with open(SETTINGS, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return
    path = data.get("blender") if isinstance(data, dict) else None
    if isinstance(path, str) and path.strip():
        BLENDER = path.strip()


def _save_settings():
    try:
        os.makedirs(os.path.dirname(SETTINGS), exist_ok=True)
        with open(SETTINGS, "w", encoding="utf-8") as handle:
            json.dump({"blender": BLENDER}, handle, indent=2)
    except OSError as exc:
        print("RenderLess: cannot save the settings (%s)." % exc)


def _blender_exe():
    return os.path.join(BLENDER, "blender.exe") if BLENDER else ""


def _libs_folder():
    """Folder where blenderless and its dependencies are installed."""
    base = os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()
    return os.path.join(base, "RenderLess", "libs")


def _main_window():
    try:
        handle = sf.ui.main_window_handle()
    except Exception:
        return None
    return wintypes.HWND(handle) if handle else None


# ---------------------------------------------------------------------------
# Pickers
# ---------------------------------------------------------------------------
def _ask_folder(title):
    """Windows folder picker; returns the chosen path or ""."""
    try:
        shell32 = ctypes.windll.shell32
        ole32 = ctypes.windll.ole32
        ole32.CoInitialize(None)
        try:
            class BROWSEINFO(ctypes.Structure):
                _fields_ = [
                    ("hwndOwner", wintypes.HWND),
                    ("pidlRoot", ctypes.c_void_p),
                    ("pszDisplayName", ctypes.c_wchar_p),
                    ("lpszTitle", ctypes.c_wchar_p),
                    ("ulFlags", ctypes.c_uint),
                    ("lpfn", ctypes.c_void_p),
                    ("lParam", ctypes.c_void_p),
                    ("iImage", ctypes.c_int),
                ]

            BIF_RETURNONLYFSDIRS = 0x00000001
            BIF_NEWDIALOGSTYLE = 0x00000040
            bi = BROWSEINFO()
            bi.hwndOwner = _main_window()
            bi.lpszTitle = title
            bi.ulFlags = BIF_RETURNONLYFSDIRS | BIF_NEWDIALOGSTYLE
            pidl = shell32.SHBrowseForFolderW(ctypes.byref(bi))
            if not pidl:
                return ""
            buffer = ctypes.create_unicode_buffer(1024)
            if not shell32.SHGetPathFromIDListW(pidl, buffer):
                return ""
            ole32.CoTaskMemFree(pidl)
            return buffer.value
        finally:
            ole32.CoUninitialize()
    except Exception as exc:
        print("RenderLess: folder picker failed (%s)." % exc)
        return ""


def _ask_file(title, initial, filters):
    """Windows file picker; returns the chosen path or ""."""
    class OpenFileName(ctypes.Structure):
        _fields_ = [
            ("lStructSize", wintypes.DWORD),
            ("hwndOwner", wintypes.HWND),
            ("hInstance", wintypes.HINSTANCE),
            ("lpstrFilter", wintypes.LPCWSTR),
            ("lpstrCustomFilter", wintypes.LPWSTR),
            ("nMaxCustFilter", wintypes.DWORD),
            ("nFilterIndex", wintypes.DWORD),
            ("lpstrFile", wintypes.LPWSTR),
            ("nMaxFile", wintypes.DWORD),
            ("lpstrFileTitle", wintypes.LPWSTR),
            ("nMaxFileTitle", wintypes.DWORD),
            ("lpstrInitialDir", wintypes.LPCWSTR),
            ("lpstrTitle", wintypes.LPCWSTR),
            ("Flags", wintypes.DWORD),
            ("nFileOffset", wintypes.WORD),
            ("nFileExtension", wintypes.WORD),
            ("lpstrDefExt", wintypes.LPCWSTR),
            ("lCustData", wintypes.LPARAM),
            ("lpfnHook", ctypes.c_void_p),
            ("lpTemplateName", wintypes.LPCWSTR),
            ("pvReserved", ctypes.c_void_p),
            ("dwReserved", wintypes.DWORD),
            ("FlagsEx", wintypes.DWORD),
        ]

    buffer = ctypes.create_unicode_buffer(1024)
    buffer.value = initial or ""
    info = OpenFileName()
    info.lStructSize = ctypes.sizeof(OpenFileName)
    info.hwndOwner = _main_window()
    info.lpstrFilter = filters
    info.lpstrFile = ctypes.cast(buffer, wintypes.LPWSTR)
    info.nMaxFile = len(buffer)
    info.lpstrTitle = title
    info.Flags = 0x00080000 | 0x00001000 | 0x00000800 | 0x00000008
    try:
        chosen = ctypes.windll.comdlg32.GetOpenFileNameW(ctypes.byref(info))
    except Exception as exc:
        print("RenderLess: file picker failed (%s)." % exc)
        return ""
    return buffer.value if chosen else ""


def _choose_blender():
    """Pick the Blender folder and remember it."""
    global BLENDER
    folder = _ask_folder("Choose the Blender folder (the one holding blender.exe)")
    if not folder:
        return
    path = os.path.join(folder, "blender.exe")
    if not os.path.isfile(path):
        print("RenderLess: no blender.exe in %s." % folder)
        return
    BLENDER = folder
    _save_settings()
    print("RenderLess: Blender set to %s" % path)


def _check_blender():
    exe = _blender_exe()
    if not exe or not os.path.isfile(exe):
        print("RenderLess: blender.exe not found (%s)." % (exe or "(not set)"))
        print("  Press 'Choose Blender' to pick the Blender folder.")
        return
    try:
        result = subprocess.run([exe, "--version"], capture_output=True,
                                text=True, errors="replace", timeout=60,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except Exception as exc:
        print("RenderLess: cannot run Blender (%s)." % exc)
        return
    lines = (result.stdout or result.stderr or "").strip().splitlines()
    print("RenderLess: %s" % (lines[0] if lines else "no output"))


# ---------------------------------------------------------------------------
# The driver run inside Blender
# ---------------------------------------------------------------------------
DRIVER = r'''import json
import os
import sys
import traceback


def _payload():
    """Read the JSON file named after the "--" separator."""
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = argv[-1:]
    with open(argv[0], "r", encoding="utf-8") as handle:
        return json.load(handle)


def _report(path, data):
    try:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(data, handle)
    except OSError:
        pass


def _world_box(objects):
    from mathutils import Vector

    low = Vector((1e18, 1e18, 1e18))
    high = Vector((-1e18, -1e18, -1e18))
    for obj in objects:
        for corner in obj.bound_box:
            point = obj.matrix_world @ Vector(corner)
            for axis in range(3):
                low[axis] = min(low[axis], point[axis])
                high[axis] = max(high[axis], point[axis])
    return low, high


def _fit(objects):
    """Center the objects on the origin and scale the whole thing to a unit box."""
    if not objects:
        raise RuntimeError("no geometry to frame")
    low, high = _world_box(objects)
    center = (low + high) / 2.0
    size = max(high[axis] - low[axis] for axis in range(3))
    if size <= 0:
        raise RuntimeError("the geometry has no size")
    factor = 1.0 / size
    for obj in objects:
        obj.location = (obj.location - center) * factor
        obj.scale = obj.scale * factor


def _patch_zoom():
    """Replace blenderless' zoom helper, which needs a 3D viewport."""
    from blenderless.scene import Scene

    def _zoom_to_all(max_iter=10, delta_min=5e-3):
        import bpy

        scene = bpy.context.scene
        objects = [o for o in scene.objects if o.type in ("MESH", "FONT")]
        _fit(objects)
        bpy.context.view_layer.update()
        cam = scene.camera
        if cam is not None and cam.data.type == "ORTHO":
            cam.data.ortho_scale = 1.35

    Scene._zoom_to_all = staticmethod(_zoom_to_all)


def _blenderless(payload):
    """Render through oqton/blenderless (its lights, camera and materials)."""
    from blenderless.camera import SphericalCoordinateCamera
    from blenderless.geometry import Mesh
    from blenderless.light import SphericalCoordinateLight
    from blenderless.material import MaterialRGBA
    from blenderless.scene import Scene

    _patch_zoom()
    scene = Scene(resolution=tuple(payload["resolution"]),
                  num_samples=int(payload["samples"]),
                  render_engine=payload["engine"],
                  transparant=False,
                  color_mode="RGB",
                  verbose=True)
    scene.add_object(Mesh(mesh_path=payload["mesh"],
                          material=MaterialRGBA(rgba=(0.8, 0.8, 0.8, 1.0))))
    scene.add_object(SphericalCoordinateCamera(azimuth=payload["azimuth"],
                                               elevation=payload["elevation"],
                                               theta=payload["theta"],
                                               zoom_to_all=True))
    for azimuth, elevation, energy in ((45.0, 60.0, 50.0),
                                       (-60.0, 40.0, 30.0),
                                       (170.0, 15.0, 20.0)):
        scene.add_object(SphericalCoordinateLight(azimuth=azimuth,
                                                  elevation=elevation,
                                                  distance=1,
                                                  energy=energy,
                                                  type="AREA"))
    scene.render(payload["out"])


def _import_mesh(path):
    import bpy

    extension = os.path.splitext(path)[1].lower()
    if extension == ".obj":
        bpy.ops.wm.obj_import(filepath=path)
    elif extension == ".stl":
        bpy.ops.wm.stl_import(filepath=path)
    elif extension == ".ply":
        bpy.ops.wm.ply_import(filepath=path)
    elif extension == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    elif extension in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    else:
        raise RuntimeError("unsupported mesh format: " + extension)


def _world(scene):
    import bpy

    world = bpy.data.worlds.new("RenderLessWorld")
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    if background is not None:
        background.inputs["Color"].default_value = (0.045, 0.045, 0.05, 1.0)
        background.inputs["Strength"].default_value = 1.0
    scene.world = world


def _clay(objects):
    """Give the imported meshes a neutral clay material when they have none."""
    import bpy

    material = bpy.data.materials.new("RenderLessClay")
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    if shader is not None:
        shader.inputs["Base Color"].default_value = (0.62, 0.62, 0.63, 1.0)
        shader.inputs["Roughness"].default_value = 0.5
        if "Metallic" in shader.inputs:
            shader.inputs["Metallic"].default_value = 0.0
    for obj in objects:
        if len(obj.data.materials) == 0:
            obj.data.materials.append(material)


def _engine(scene, payload):
    """Set the render engine, stepping down when this Blender lacks the wanted one."""
    wanted = payload["engine"]
    if wanted == "CYCLES":
        choices = ["CYCLES"]
    else:
        choices = [wanted, "BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "BLENDER_WORKBENCH"]
    for name in choices:
        try:
            scene.render.engine = name
        except TypeError:
            continue
        return name
    raise RuntimeError("no render engine among " + ", ".join(choices))


def _plain(payload):
    """A dependency free render: import, frame, three area lights, render."""
    import bpy
    import math
    from mathutils import Quaternion, Vector

    bpy.ops.wm.read_factory_settings(use_empty=True)
    _import_mesh(payload["mesh"])
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        raise RuntimeError("no mesh in " + payload["mesh"])
    _fit(meshes)
    _clay(meshes)
    bpy.context.view_layer.update()

    scene = bpy.context.scene
    width, height = payload["resolution"]
    scene.render.resolution_x = int(width)
    scene.render.resolution_y = int(height)
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = payload["out"]
    _world(scene)

    azimuth = math.radians(payload["azimuth"])
    elevation = math.radians(payload["elevation"])
    roll = math.radians(payload["theta"])

    def direction(az, el, distance):
        return Vector((math.cos(el) * math.cos(az),
                       math.cos(el) * math.sin(az),
                       math.sin(el))) * distance

    cam_data = bpy.data.cameras.new("RenderLessCamera")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 1.35
    cam_data.clip_start = 0.01
    cam_data.clip_end = 100.0
    cam = bpy.data.objects.new("RenderLessCamera", cam_data)
    scene.collection.objects.link(cam)
    cam.location = direction(azimuth, elevation, 4.0)
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = ((-cam.location).to_track_quat("-Z", "Y")
                               @ Quaternion((0.0, 0.0, 1.0), roll))
    scene.camera = cam

    lights = ((azimuth - 0.7, elevation + 0.7, 380.0),
              (azimuth + 1.5, elevation + 0.2, 150.0),
              (azimuth - 2.3, elevation - 0.9, 90.0))
    for az, el, energy in lights:
        light_data = bpy.data.lights.new("RenderLessLight", type="AREA")
        light_data.energy = energy
        light_data.shape = "DISK"
        light_data.size = 4.0
        holder = bpy.data.objects.new("RenderLessLight", light_data)
        scene.collection.objects.link(holder)
        holder.location = direction(az, el, 4.0)
        holder.rotation_mode = "QUATERNION"
        holder.rotation_quaternion = (-holder.location).to_track_quat("-Z", "Y")

    engine = _engine(scene, payload)
    if engine == "CYCLES":
        scene.cycles.samples = max(1, int(payload["samples"]))
        scene.cycles.use_denoising = True
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.device = "CPU"
        scene.cycles.max_bounces = 6
    elif engine.startswith("BLENDER_EEVEE"):
        try:
            scene.eevee.taa_render_samples = max(8, int(payload["samples"]))
        except AttributeError:
            pass

    bpy.ops.render.render(write_still=True)


def main():
    payload = _payload()
    report = payload["status"]
    try:
        libs = payload.get("libs")
        if libs and os.path.isdir(libs) and libs not in sys.path:
            sys.path.insert(0, libs)

        import importlib.util

        if importlib.util.find_spec("blenderless") is None:
            mode = "builtin"
            _plain(payload)
        else:
            mode = "blenderless"
            try:
                _blenderless(payload)
            except Exception as exc:
                print("RenderLess: blenderless path failed (%s)" % exc)
                traceback.print_exc()
                print("RenderLess: falling back to the builtin renderer.")
                mode = "builtin"
                _plain(payload)

        if not os.path.isfile(payload["out"]):
            raise RuntimeError("the render wrote no file")
        _report(report, {"ok": True, "out": payload["out"], "mode": mode})
    except Exception:
        traceback.print_exc()
        _report(report, {"ok": False, "out": "", "error": traceback.format_exc()})
        raise SystemExit(1)


main()
'''


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------
def _export_active(filepath):
    """Write the active Part alone as OBJ, leaving the other Parts' visibility as it was."""
    doc = sf.document()
    index = doc.active_part
    saved = [(i, bool(part["visible"])) for i, part in enumerate(doc.parts)]
    try:
        if not saved[index][1]:
            sf.run("part_visibility", index=index, visible=True)
        for i, visible in saved:
            if i != index and visible:
                sf.run("part_visibility", index=i, visible=False)
        return sf.run("save_obj", path=filepath)
    finally:
        for i, visible in saved:
            sf.run("part_visibility", index=i, visible=visible)


def _open_image(path):
    try:
        os.startfile(path)
    except Exception as exc:
        print("RenderLess: cannot open %s (%s)." % (path, exc))


def render(mesh="", resolution=RESOLUTION, samples=SAMPLES, azimuth=AZIMUTH,
           elevation=ELEVATION, theta=THETA, quick=QUICK, open_image=True):
    """Render a mesh (or the active Part) with a headless Blender.

    The driver runs blender.exe in background, loads the mesh, frames it, and
    writes a PNG into the renders folder. Returns the PNG path, or None.
    """
    global _last
    exe = _blender_exe()
    if not exe or not os.path.isfile(exe):
        print("RenderLess: blender.exe not found (%s)." % (exe or "(not set)"))
        print("  Press 'Choose Blender' to pick the Blender folder.")
        return None

    folder = tempfile.mkdtemp(prefix="sf_renderless_")
    try:
        source = (mesh or "").strip()
        name = "render"
        if not source:
            doc = sf.document()
            if not doc.parts:
                print("RenderLess: the scene is empty and no mesh file is chosen.")
                return None
            name = doc.parts[doc.active_part]["name"] or "part"
            source = os.path.join(folder, "part.obj")
            print("RenderLess: exporting the active Part \"%s\"..." % name)
            _export_active(source)
        else:
            name = os.path.splitext(os.path.basename(source))[0] or "render"
        if not os.path.isfile(source):
            print("RenderLess: mesh file not found: %s" % source)
            return None

        width = max(64, min(8192, int(round(float(resolution)))))
        sample_count = max(1, min(4096, int(round(float(samples)))))

        os.makedirs(OUTPUT, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        out = os.path.join(OUTPUT, "%s_%s.png" % (name, stamp))

        payload = {
            "mesh": source,
            "out": out,
            "status": os.path.join(folder, "status.json"),
            "resolution": [width, width],
            "samples": sample_count,
            "azimuth": float(azimuth),
            "elevation": float(elevation),
            "theta": float(theta),
            "engine": "BLENDER_EEVEE_NEXT" if quick else "CYCLES",
            "libs": _libs_folder(),
        }
        driver = os.path.join(folder, "renderless_driver.py")
        payload_path = os.path.join(folder, "payload.json")
        with open(driver, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(DRIVER)
        with open(payload_path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)

        command = [exe, "--background", "--factory-startup",
                   "--python", driver, "--", payload_path]
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        print("RenderLess: %dx%d, %d samples, %s..."
              % (width, width, sample_count,
                 "EEVEE quick" if quick else "Cycles"))
        started = time.time()
        try:
            result = subprocess.run(command, capture_output=True, text=True,
                                    errors="replace", timeout=TIMEOUT,
                                    creationflags=flags)
        except subprocess.TimeoutExpired:
            print("RenderLess: Blender did not finish in %d s." % TIMEOUT)
            return None
        except OSError as exc:
            print("RenderLess: cannot start Blender (%s)." % exc)
            return None

        status = {}
        if os.path.isfile(payload["status"]):
            try:
                with open(payload["status"], "r", encoding="utf-8") as handle:
                    status = json.load(handle)
            except (OSError, ValueError):
                status = {}
        if not status.get("ok"):
            details = (status.get("error") or result.stderr or result.stdout or "").strip()
            print("RenderLess: the render failed:")
            for line in details.splitlines()[-12:]:
                print("  " + line)
            return None

        path = status.get("out") or out
        if not os.path.isfile(path):
            print("RenderLess: no image written.")
            return None
        _last = path
        print("RenderLess: %s (%.1f s, %s)"
              % (path, time.time() - started, status.get("mode", "builtin")))
        if open_image:
            _open_image(path)
        return path
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def _blender_label():
    """Say which Blender answers, without printing the whole path."""
    exe = _blender_exe()
    if not exe or not os.path.isfile(exe):
        return "Blender: not found"
    match = re.search(r"blender-(\d+(?:\.\d+)+)", exe, re.IGNORECASE)
    return "Blender: %s" % (match.group(1) if match else "found")


def _open_last():
    if _last and os.path.isfile(_last):
        _open_image(_last)
        return
    if os.path.isdir(OUTPUT):
        os.startfile(OUTPUT)
    else:
        print("RenderLess: no render yet.")


def _panel_value(control, fallback):
    try:
        value = sf.ui.value("renderless." + control)
    except Exception:
        return fallback
    return fallback if value is None else value


def _from_panel():
    render(mesh=_mesh,
           resolution=_panel_value("resolution", RESOLUTION),
           samples=_panel_value("samples", SAMPLES),
           azimuth=_panel_value("azimuth", AZIMUTH),
           elevation=_panel_value("elevation", ELEVATION),
           theta=_panel_value("theta", THETA),
           quick=bool(_panel_value("quick", QUICK)))


def _refresh_ui():
    """Redraw the panel so the mesh label follows the chosen file."""
    try:
        _declare_ui()
        _place_ui()
    except Exception as exc:
        print("RenderLess: reload the script to refresh the panel (%s)" % exc)


def _choose_mesh():
    global _mesh
    path = _ask_file("Choose the mesh file to render", _mesh, MESH_FILTER)
    if not path:
        return
    _mesh = path
    print("RenderLess: mesh set to %s" % _mesh)
    _refresh_ui()


def _clear_mesh():
    """Go back to rendering the active Part."""
    global _mesh
    _mesh = ""
    print("RenderLess: mesh cleared, the active Part is rendered.")
    _refresh_ui()


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------
def _declare_ui():
    sf.ui.action("renderless.run", "Render with Blender", _from_panel, icon="play",
                 help="Render the chosen mesh, or the active Part, with a "
                      "headless Blender and open the PNG")
    sf.ui.action("renderless.blender", "Choose Blender", _choose_blender,
                 icon="box",
                 help="Pick the Blender folder holding blender.exe; it is remembered")
    sf.ui.action("renderless.check", "Check Blender", _check_blender,
                 icon="settings",
                 help="Run blender.exe --version to confirm it answers")
    sf.ui.action("renderless.mesh", "Choose mesh file", _choose_mesh,
                 icon="file-code",
                 help="Pick the mesh to render; leave it empty to render the active Part")
    sf.ui.action("renderless.clear", "Clear mesh file", _clear_mesh,
                 icon="scissors",
                 help="Forget the chosen mesh and render the active Part again")
    sf.ui.action("renderless.open", "Open last render", _open_last,
                 icon="download",
                 help="Open the last PNG, or the renders folder")

    panel = sf.ui.panel("renderless", "RenderLess")
    panel.label("Headless Blender render")
    panel.label(_blender_label())
    panel.button("renderless.blender", label="Choose Blender")
    panel.button("renderless.check", label="Check Blender")
    panel.separator()
    panel.label("Mesh: %s" % (os.path.basename(_mesh) if _mesh else "(active Part)"))
    panel.button("renderless.mesh", label="Choose mesh file")
    panel.button("renderless.clear", label="Clear mesh file")
    panel.separator()
    panel.slider("resolution", "Resolution (square)", RESOLUTION, 256, 4096,
                 integer=True)
    panel.slider("samples", "Samples", SAMPLES, 1, 512, integer=True)
    panel.slider("azimuth", "Azimuth", AZIMUTH, 0, 360, integer=True)
    panel.slider("elevation", "Elevation", ELEVATION, -90, 90, integer=True)
    panel.slider("theta", "Roll (theta)", THETA, 0, 360, integer=True)
    panel.checkbox("quick", "Quick render (EEVEE)", QUICK)
    panel.separator()
    panel.button("renderless.run", label="Render with Blender")
    panel.button("renderless.open", label="Open last render")
    panel.separator()
    panel.label("Renders go to %s" % OUTPUT)


def _place_ui():
    sf.ui.place("renderless.run", "top")
    sf.ui.place("renderless", "my_panel")


if hasattr(sf, "ui"):
    _load_settings()
    _declare_ui()
    _place_ui()
    print("RenderLess: 'Render with Blender', 'Choose Blender', 'Check Blender',")
    print("  'Choose mesh file', 'Clear mesh file' and 'Open last render' added.")
else:
    print("RenderLess: sf.ui missing (SculptForge 0.13.8+ required); call render()")
    print("  from the Python console.")
