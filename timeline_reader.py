# SPDX-FileCopyrightText: 2026 
# SPDX-License-Identifier: CC0-1.0
#
# Written in 2026. To the extent possible under law, the author(s) have dedicated 
# all copyright and related and neighboring rights to this software to the public 
# domain worldwide. This software is distributed without any warranty. 
# You should have received a copy of the CC0 Public Domain Dedication along with this software. 
# If not, see <http://creativecommons.org/publicdomain/zero/1.0/>.

"""Read the Sculpt Timeline: step through the branch at a set pace."""

import re

import sculptforge as sf

# How long one step stays on screen, in seconds.
TIME_MIN = 0.1
TIME_MAX = 1.0
TIME_DEFAULT = 0.5

# sf.ui.timer's floor, in milliseconds.
MIN_INTERVAL_MS = 10

PREFIX = "timeline_reader"
TITLE = "Timeline Reader"

_STEP_COUNT = re.compile(r"Timeline:\s*(\d+)\s+steps?\b")

# The running timer, the step shown and the last step of the branch. They are
# kept on the sculptforge module itself, so a re-run of this file (which starts
# a fresh namespace) still finds the timer the previous version started and
# stops it before starting its own.
_STATE = getattr(sf, "_timeline_reader_state", None)
if _STATE is None:
    _STATE = {"timer": None, "index": 0, "last": 0}
    setattr(sf, "_timeline_reader_state", _STATE)

# The "time" slider's value, in seconds: the time between two steps.
timeValue = TIME_DEFAULT


def _steps():
    """Steps on the active branch, or None when the answer cannot be read."""
    try:
        text = sf.run("timeline_info")
    except Exception as exc:
        print("%s: the Timeline cannot be read: %s" % (TITLE, exc))
        return None
    match = _STEP_COUNT.search(str(text or ""))
    if match is None:
        print("%s: unexpected answer from the Timeline: %s" % (TITLE, text))
        return None
    return int(match.group(1))


def _seek(index):
    """Show step `index`; False when it cannot be shown."""
    try:
        sf.run("timeline_seek", index=int(index))
        return True
    except Exception as exc:
        print("%s: step %d cannot be shown: %s" % (TITLE, index, exc))
        return False


def stop():
    """Stop stepping; True when the reader was running."""
    timer = _STATE["timer"]
    _STATE["timer"] = None
    if timer is None:
        return False
    try:
        sf.ui.cancel_timer(timer)
    except Exception as exc:
        print("%s: the timer cannot be stopped: %s" % (TITLE, exc))
        return False
    print("%s: stopped on step %d." % (TITLE, _STATE["index"]))
    return True


def _tick():
    """One step forward; stops itself on the last step."""
    if _STATE["index"] >= _STATE["last"]:
        stop()
        return
    _STATE["index"] += 1
    if not _seek(_STATE["index"]):
        stop()
        return
    if _STATE["index"] >= _STATE["last"]:
        print("%s: last step (%d) shown." % (TITLE, _STATE["last"]))
        stop()


def read(time_value=None):
    """Show the branch from step 0, one step every `time_value` seconds.

    The pace is the "time" slider's value when `time_value` is left out, held
    between 0.1 and 1 second. The reader only shows past steps: the history is
    not changed, and the last step of the branch is where it stops. Pressing
    it again first restarts from step 0.

    Returns True when the reader started, False otherwise.
    """
    global timeValue
    if time_value is not None:
        timeValue = float(time_value)
    try:
        timeValue = float(timeValue)
    except (TypeError, ValueError):
        timeValue = TIME_DEFAULT
    timeValue = max(TIME_MIN, min(TIME_MAX, timeValue))

    steps = _steps()
    if steps is None:
        return False
    if steps < 1:
        print("%s: the branch has no steps to read." % TITLE)
        return False

    stop()
    if not _seek(0):
        return False

    _STATE["index"] = 0
    _STATE["last"] = steps

    interval = max(MIN_INTERVAL_MS, int(round(timeValue * 1000.0)))
    try:
        _STATE["timer"] = sf.ui.timer(_tick, interval)
    except Exception as exc:
        print("%s: the timer cannot start: %s" % (TITLE, exc))
        return False

    print("%s: step 0 shown, then one step every %.2f s, up to step %d."
          % (TITLE, timeValue, steps))
    return True


def _panel_value(control, fallback):
    """Value of a panel control, or the default value."""
    try:
        value = sf.ui.value(PREFIX + "." + control)
    except Exception:
        return fallback
    return fallback if value is None else value


def _from_panel():
    read(_panel_value("time", TIME_DEFAULT))


def _stop_from_panel():
    if not stop():
        print("%s: the reader is not running." % TITLE)


def _declare_ui():
    sf.ui.action(
        PREFIX + ".read.run", "Read the Timeline", _from_panel,
        help="Show the active branch from step 0, then step forward every "
             "\"Time\" seconds, up to its last step. The reader only shows "
             "past steps: the history is left as it is.")
    sf.ui.action(
        PREFIX + ".read.stop", "Stop Reading", _stop_from_panel,
        help="Stop the reader where it is; the Timeline keeps showing the "
             "step it reached.")

    panel = sf.ui.panel(PREFIX, TITLE)
    panel.label("Steps the Timeline forward at a set pace")
    panel.separator()
    panel.slider("time", "Time between two steps (0.1 to 1 second)",
                 TIME_DEFAULT, TIME_MIN, TIME_MAX,
                 help="How long each step stays on screen, in seconds.")
    panel.button(PREFIX + ".read.run")
    panel.button(PREFIX + ".read.stop")
    panel.separator()
    panel.label("Starts at step 0, ends on the last step of the branch.")

    sf.ui.place(PREFIX + ".read.run", "top")
    sf.ui.place(PREFIX, "my_panel")


if hasattr(sf, "ui"):
    _declare_ui()
    print("%s: \"Read the Timeline\" button added (top shelf, My Panel, "
          "F3 palette)." % TITLE)
else:
    print("%s: sf.ui missing (SculptForge 0.13.8+ required); call read() "
          "from the Python console." % TITLE)
