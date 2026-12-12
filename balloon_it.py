# SPDX-FileCopyrightText: 2026 
# SPDX-License-Identifier: CC0-1.0
#
# Written in 2026. To the extent possible under law, the author(s) have dedicated 
# all copyright and related and neighboring rights to this software to the public 
# domain worldwide. This software is distributed without any warranty. 
# You should have received a copy of the CC0 Public Domain Dedication along with this software. 
# If not, see <http://creativecommons.org/publicdomain/zero/1.0/>.

import sculptforge as sf

BALLOON = 80
CLEAR_MASK = True
INVERT_MASK = True
INVERT_VALUE = False

PREFIX = "balloon_it"
TITLE = "Balloon It"

# Preset buttons: 0, 10, 20, ... 100
BALLOON_STEPS = tuple(range(0, 101, 10))


def _mask_stats(mask):
    """(masked vertices, total), with or without NumPy."""
    if mask is None:
        return 0, 0
    try:
        return int((mask > 0.5).sum()), int(mask.size)
    except (AttributeError, TypeError):
        return sum(1 for v in mask if float(v) > 0.5), len(mask)


def _try(command, **params):
    """Run a command without stopping the script if it fails."""
    try:
        message = sf.run(command, **params)
        if message:
            print("  " + str(message))
        return True
    except Exception as exc:
        print("  " + command + " skipped: " + str(exc))
        return False


def balloon(amount=BALLOON, clear_mask=CLEAR_MASK, invert_mask=INVERT_MASK,
            invert_value=INVERT_VALUE):
    """Balloon the masked area of the active Part, then clear the mask.

    Without a mask the Balloon deformation is applied to the whole mesh, so
    the script also works on an unmasked Part. When a mask exists it is the
    area the balloon works on; with invert_mask the mask is inverted first, so
    the balloon works on everything that was left unpainted. The amount runs
    from 0 (nothing) to 100 (full inflate); 0 changes nothing and leaves the
    mask in place. With invert_value the amount is sent with the opposite
    sign, so the same 0…100 range deflates instead of inflates. Each call is
    one undo step.

    Returns True when the Balloon was applied, False otherwise.
    """
    doc = sf.document()
    if not doc.parts:
        print("%s: the scene is empty, there is nothing to balloon." % TITLE)
        return False

    part = doc.parts[doc.active_part]
    masked, total = _mask_stats(doc.mask)

    value = max(0, min(100, int(round(float(amount)))))
    if value == 0:
        print("%s: Balloon 0 on \"%s\": nothing to change, %s."
              % (TITLE, part["name"],
                 "the mask stays" if masked else "the mesh stays"))
        return False

    signed = -value if invert_value else value

    if masked == 0:
        print("%s: no mask on \"%s\", the balloon applies to the whole mesh."
              % (TITLE, part["name"]))
    elif invert_mask:
        if not _try("mask_invert"):
            print("  The balloon is left out; \"%s\" keeps its shape."
                  % part["name"])
            return False
        masked, total = _mask_stats(sf.document().mask)
        if masked == 0:
            print("%s: the mask covered the whole Part, so it is now empty; "
                  "the balloon applies to the whole mesh." % TITLE)
        else:
            print("%s: mask inverted on \"%s\" (%d/%d vertices masked)."
                  % (TITLE, part["name"], masked, total))

    if not _try("deform_balloon", amount=signed):
        print("  Balloon left out; \"%s\" keeps its shape, the mask stays."
              % part["name"])
        return False
    if masked:
        print("%s: Balloon %d on \"%s\" (%d/%d vertices masked)%s."
              % (TITLE, signed, part["name"], masked, total,
                 ", values inverted" if invert_value else ""))
    else:
        print("%s: Balloon %d on \"%s\" (whole mesh)%s."
              % (TITLE, signed, part["name"],
                 ", values inverted" if invert_value else ""))

    if clear_mask and masked:
        if _try("mask_clear"):
            print("  Mask cleared on \"%s\"." % part["name"])
        else:
            print("  The mask could not be cleared; clear it by hand.")
    return True


def _panel_value(control, fallback):
    """Value of a panel control, or the default value."""
    try:
        value = sf.ui.value(PREFIX + "." + control)
    except Exception:
        return fallback
    return fallback if value is None else value


def _inverted():
    """State of the "Invert the mask" checkbox."""
    return bool(_panel_value("invert", INVERT_MASK))


def _values_inverted():
    """State of the "Invert values" checkbox."""
    return bool(_panel_value("values", INVERT_VALUE))


def _from_panel():
    balloon(_panel_value("balloon", BALLOON), CLEAR_MASK, _inverted(),
            _values_inverted())


def _button(value):
    """Callback of a preset button: apply that value as it is."""
    return lambda: balloon(value, CLEAR_MASK, _inverted(), _values_inverted())


def _action_id(value):
    """Stable, unique action id: balloon_it.balloon.p40 / z0."""
    if value > 0:
        return "%s.balloon.p%d" % (PREFIX, value)
    return "%s.balloon.z0" % PREFIX


def _label(value):
    """Button text: 0, 10, 20, ... 100."""
    return "%d" % value


def _declare_ui():
    sf.ui.action(
        PREFIX + ".balloon.run", "Balloon !", _from_panel, icon="move",
        help="Balloon the masked area of the active Part by the slider's "
             "amount (0 to 100), then clear its mask; with no mask the whole "
             "mesh is ballooned. Tick \"Invert the mask\" to work on the "
             "unpainted area instead, and \"Invert values\" to deflate instead "
             "of inflate")
    panel = sf.ui.panel(PREFIX, TITLE)

    panel.label("Paint a mask (optional), then press Balloon !")
    panel.separator()
    panel.slider("balloon", "Balloon amount (0 to 100)", BALLOON,
                 0, 100, integer=True)
    panel.checkbox("invert", "Invert the mask before ballooning", INVERT_MASK)
    panel.checkbox("values", "Invert values (deflate instead of inflate)",
                   INVERT_VALUE)
    panel.button(PREFIX + ".balloon.run")
    panel.separator()

    panel.label("Presets: each applies its own value, then clears the mask")
    for value in BALLOON_STEPS:
        aid = _action_id(value)
        label = _label(value)
        sf.ui.action(
            aid, label, _button(value), icon="move",
            help="Inflates (or deflates, with \"Invert values\") the masked "
                 "area of the active Part by this percentage, applied as it "
                 "is; with no mask the whole mesh is ballooned. Each press is "
                 "one undo step, 0 changes nothing, and the mask is cleared "
                 "afterwards.")
        panel.button(aid)

    sf.ui.place(PREFIX + ".balloon.run", "top")
    sf.ui.place(PREFIX, "my_panel")


if hasattr(sf, "ui"):
    _declare_ui()
    print("%s: \"Balloon !\" button added (top shelf, My Panel, F3 palette)."
          % TITLE)
else:
    print("%s: sf.ui missing (SculptForge 0.13.8+ required); "
          "call balloon() from the Python console." % TITLE)
