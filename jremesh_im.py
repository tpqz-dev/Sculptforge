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
import shutil
import subprocess
import tempfile
from ctypes import wintypes

import sculptforge as sf

EXE = r"E:\Blender\Instant Meshes.exe"
VERTICES = 4000
CREASE = 0
SMOOTH = 2
DETERMINISTIC = False
DOMINANT = False
INTRINSIC = False
BOUNDARIES = False
CLOSE_HOLES = False
HIDE_SOURCE = True
SHADE_SMOOTH = True
RESULT_SUFFIX = "_IM"
TIMEOUT = 600

SETTINGS = os.path.join(os.environ.get("APPDATA") or tempfile.gettempdir(),
                        "SculptForge", "SculptForge", "jremesh_im.json")

UNITS = ((1.0, "m"), (1000.0, "mm"), (100.0, "cm"), (39.3701, "in"))

FILTER = ("Instant Meshes (Instant Meshes.exe)\0Instant Meshes.exe\0"
          "Applications (*.exe)\0*.exe\0"
          "All files (*.*)\0*.*\0\0")


def _load_settings():
    """Read the remembered executable path."""
    global EXE
    try:
        with open(SETTINGS, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return
    path = data.get("executable") if isinstance(data, dict) else None
    if isinstance(path, str) and path.strip():
        EXE = path.strip()


def _save_settings():
    try:
        os.makedirs(os.path.dirname(SETTINGS), exist_ok=True)
        with open(SETTINGS, "w", encoding="utf-8") as handle:
            json.dump({"executable": EXE}, handle, indent=2)
    except OSError as exc:
        print("JRemesh IM: could not save the executable path (%s)." % exc)


def executable():
    """The Instant Meshes executable in use."""
    return EXE


def set_executable(path):
    """Use this executable from now on, and remember it."""
    global EXE
    text = str(path or "").strip().strip('"')
    if not text:
        print("JRemesh IM: empty path ignored.")
        return False
    full = os.path.abspath(os.path.expanduser(text))
    if not os.path.isfile(full):
        print("JRemesh IM: not a file: %s" % full)
        return False
    EXE = full
    _save_settings()
    print("JRemesh IM: executable set to %s" % EXE)
    return True


def _main_window():
    try:
        handle = sf.ui.main_window_handle()
    except Exception:
        return None
    return wintypes.HWND(handle) if handle else None


def _ask_file(title, initial):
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
    info.lpstrFilter = FILTER
    info.lpstrFile = ctypes.cast(buffer, wintypes.LPWSTR)
    info.nMaxFile = len(buffer)
    info.lpstrTitle = title
    info.lpstrDefExt = "exe"
    info.Flags = 0x00080000 | 0x00001000 | 0x00000800 | 0x00000008
    try:
        chosen = ctypes.windll.comdlg32.GetOpenFileNameW(ctypes.byref(info))
    except Exception as exc:
        print("JRemesh IM: file picker failed (%s)." % exc)
        return ""
    return buffer.value if chosen else ""


def _choose_executable():
    initial = EXE if os.path.isfile(EXE) else ""
    path = _ask_file("Choose the Instant Meshes application", initial)
    if path and set_executable(path):
        _declare_ui()


def _check_executable():
    exe = EXE
    if not exe or not os.path.isfile(exe):
        print("JRemesh IM: executable not set or missing: %s"
              % (exe or "(none)"))
        print("  Press Choose executable to pick Instant Meshes.exe.")
        return
    try:
        result = subprocess.run([exe, "--help"], capture_output=True,
                                text=True, timeout=20)
    except Exception as exc:
        print("JRemesh IM: cannot run %s (%s)." % (exe, exc))
        return
    lines = (result.stdout or result.stderr or "").strip().splitlines()
    print("JRemesh IM: %s" % (lines[0] if lines else "no output"))


def _bounds(points):
    low = [float("inf")] * 3
    high = [float("-inf")] * 3
    for point in points:
        for axis in range(3):
            value = float(point[axis])
            if value < low[axis]:
                low[axis] = value
            if value > high[axis]:
                high[axis] = value
    return low, high


def _obj_bounds(filepath):
    """Vertex bounds and vertex count of a Wavefront OBJ."""
    low = [float("inf")] * 3
    high = [float("-inf")] * 3
    count = 0
    with open(filepath, "r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if not line.startswith("v "):
                continue
            parts = line.split()
            if len(parts) < 4:
                continue
            count += 1
            for axis in range(3):
                value = float(parts[axis + 1])
                if value < low[axis]:
                    low[axis] = value
                if value > high[axis]:
                    high[axis] = value
    return low, high, count


def _side(low, high):
    return max(high[axis] - low[axis] for axis in range(3))


def _unit_for(scale):
    """The unit whose factor is this many file units per scene unit."""
    for factor, name in UNITS:
        if abs(scale - factor) <= factor * 0.02:
            return name
    return None


def _rescale_obj(filepath, factor):
    """Divide every vertex by factor, in place."""
    temporary = filepath + ".scaled"
    with open(filepath, "r", encoding="utf-8", errors="replace") as source:
        with open(temporary, "w", encoding="utf-8", newline="\n") as target:
            for line in source:
                if line.startswith("v "):
                    parts = line.split()
                    if len(parts) >= 4:
                        values = [float(parts[axis]) / factor for axis in (1, 2, 3)]
                        tail = "".join(" " + part for part in parts[4:])
                        target.write("v " + " ".join(repr(v) for v in values) + tail + "\n")
                        continue
                target.write(line)
    os.replace(temporary, filepath)


def _strip_normals(filepath):
    """Drop Instant Meshes' per-face normals so the Part shades from its own surface."""
    temporary = filepath + ".plain"
    with open(filepath, "r", encoding="utf-8", errors="replace") as source:
        with open(temporary, "w", encoding="utf-8", newline="\n") as target:
            for line in source:
                if line.startswith("vn "):
                    continue
                if line.startswith("f "):
                    parts = line.split()
                    corners = [part.split("/")[0] for part in parts[1:]]
                    target.write("f " + " ".join(corners) + "\n")
                    continue
                target.write(line)
    os.replace(temporary, filepath)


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


def remesh(vertices=VERTICES, crease=CREASE, smooth=SMOOTH,
           deterministic=DETERMINISTIC, dominant=DOMINANT,
           intrinsic=INTRINSIC, boundaries=BOUNDARIES,
           close_holes=CLOSE_HOLES, hide_source=HIDE_SOURCE,
           shade_smooth=SHADE_SMOOTH):
    """Quad remesh the active Part with Instant Meshes and append the result.

    The Part is exported as OBJ, remeshed by the executable in batch mode and
    imported back as a new Part named "<name>_IM"; the source is hidden and
    the result selected. Returns the index of the new Part, or None.
    """
    doc = sf.document()
    if not doc.parts:
        print("JRemesh IM: the scene is empty, nothing to remesh.")
        return None
    if not EXE or not os.path.isfile(EXE):
        print("JRemesh IM: choose the Instant Meshes executable first")
        print("  (Choose executable), or edit EXE at the top of the script.")
        return None

    index = doc.active_part
    source_name = doc.parts[index]["name"]
    before = doc.parts[index]["triangles"]
    if before < 4:
        print("JRemesh IM: \"%s\" has too few triangles to remesh." % source_name)
        return None

    if close_holes:
        print("JRemesh IM: filling the open boundaries first...")
        sf.run("close_holes")
        doc = sf.document()
        before = doc.parts[index]["triangles"]

    target_vertices = max(10, min(1000000, int(round(float(vertices)))))
    crease = max(0, min(180, int(round(float(crease)))))
    smooth = max(0, min(10, int(round(float(smooth)))))

    folder = tempfile.mkdtemp(prefix="sf_jremesh_")
    source = os.path.join(folder, "source.obj")
    target = os.path.join(folder, "remeshed.obj")
    try:
        print("JRemesh IM: exporting \"%s\" (%d triangles)..." % (source_name, before))
        _export_active(source)

        file_low, file_high, count = _obj_bounds(source)
        if count == 0:
            print("JRemesh IM: the export holds no vertex, stopping.")
            return None

        scene_low, scene_high = _bounds(doc.vertices)
        scene_side = _side(scene_low, scene_high)
        scale = _side(file_low, file_high) / scene_side if scene_side > 0 else 1.0
        unit = _unit_for(scale)

        command = [EXE, "-v", str(target_vertices), "-c", str(crease),
                   "-S", str(smooth), "-o", target]
        if deterministic:
            command.append("-d")
        if dominant:
            command.append("-D")
        if intrinsic:
            command.append("-i")
        if boundaries:
            command.append("-b")
        command.append(source)

        print("JRemesh IM: %s" % " ".join(command))
        try:
            result = subprocess.run(command, capture_output=True, text=True,
                                    timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            print("JRemesh IM: Instant Meshes did not finish in %d s." % TIMEOUT)
            return None
        except OSError as exc:
            print("JRemesh IM: cannot start Instant Meshes (%s)." % exc)
            return None

        if result.returncode != 0:
            details = (result.stderr or result.stdout or "").strip()
            print("JRemesh IM: Instant Meshes failed (%d): %s"
                  % (result.returncode, details[-500:]))
            return None
        if not os.path.isfile(target):
            print("JRemesh IM: Instant Meshes wrote no output file.")
            return None

        if unit is None:
            _rescale_obj(target, scale)
            unit = "m"

        _strip_normals(target)

        sf.run("part_append", path=target,
               name=source_name + RESULT_SUFFIX, unit=unit)

        doc = sf.document()
        result_index = doc.active_part
        sf.run("part_shading", mode="smooth" if shade_smooth else "flat",
               index=result_index)
        if hide_source:
            sf.run("part_visibility", index=index, visible=False)
        sf.run("part_select", index=result_index)

        after = doc.parts[result_index]["triangles"]
        print("JRemesh IM: \"%s\" %d -> %d triangles (%s)."
              % (doc.parts[result_index]["name"], before, after, EXE))
        return result_index
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def _panel_value(control, fallback):
    try:
        value = sf.ui.value("jremesh_im." + control)
    except Exception:
        return fallback
    return fallback if value is None else value


def _from_panel():
    remesh(
        vertices=_panel_value("vertices", VERTICES),
        crease=_panel_value("crease", CREASE),
        smooth=_panel_value("smooth", SMOOTH),
        deterministic=bool(_panel_value("deterministic", DETERMINISTIC)),
        dominant=bool(_panel_value("dominant", DOMINANT)),
        intrinsic=bool(_panel_value("intrinsic", INTRINSIC)),
        boundaries=bool(_panel_value("boundaries", BOUNDARIES)),
        close_holes=bool(_panel_value("close_holes", CLOSE_HOLES)),
        hide_source=bool(_panel_value("hide_source", HIDE_SOURCE)),
        shade_smooth=bool(_panel_value("shade_smooth", SHADE_SMOOTH)),
    )


def _declare_ui():
    sf.ui.action(
        "jremesh_im.run", "Remesh with Instant Meshes", _from_panel, icon="grid",
        help="Export the active Part, quad remesh it with the Instant Meshes "
             "executable and append the result as a new Part")
    sf.ui.action(
        "jremesh_im.exe", "Choose Instant Meshes", _choose_executable,
        icon="file-code",
        help="Pick the Instant Meshes.exe location; it is remembered")
    sf.ui.action(
        "jremesh_im.check", "Check Instant Meshes", _check_executable,
        icon="settings",
        help="Run the executable with --help to confirm it answers")

    panel = sf.ui.panel("jremesh_im", "JRemesh IM")
    panel.label("Instant Meshes quad remesh of the active Part")
    panel.label("Executable: " + (EXE or "(not set)"))
    panel.button("jremesh_im.exe")
    panel.button("jremesh_im.check")
    panel.separator()
    panel.slider("vertices", "Vertices (Instant Meshes rounds it up)",
                 VERTICES, 10, 200000, integer=True)
    panel.slider("crease", "Crease degrees", CREASE, 0, 180, integer=True)
    panel.slider("smooth", "Smooth iterations", SMOOTH, 0, 10, integer=True)
    panel.checkbox("deterministic", "Deterministic (slower)", DETERMINISTIC)
    panel.checkbox("dominant", "Tri/quad dominant", DOMINANT)
    panel.checkbox("intrinsic", "Intrinsic", INTRINSIC)
    panel.checkbox("boundaries", "Align to boundaries", BOUNDARIES)
    panel.checkbox("close_holes", "Fill holes before the remesh", CLOSE_HOLES)
    panel.separator()
    panel.checkbox("hide_source", "Hide the source Part", HIDE_SOURCE)
    panel.checkbox("shade_smooth", "Shade smooth", SHADE_SMOOTH)
    panel.button("jremesh_im.run")


def _place_ui():
    sf.ui.place("jremesh_im.run", "top")
    sf.ui.place("jremesh_im", "my_panel")


if hasattr(sf, "ui"):
    _load_settings()
    _declare_ui()
    _place_ui()
    print("JRemesh IM: \"Remesh with Instant Meshes\" added (top shelf, "
          "My Panel, F3 palette).")
else:
    print("JRemesh IM: sf.ui missing (SculptForge 0.13.8+ required); "
          "call remesh() from the Python console.")
