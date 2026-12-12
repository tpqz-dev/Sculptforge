# Balloon It — short user manual

**What it does.** Balloon It inflates the masked area of the active Part, then clears the mask. It is the Balloon part of *Blob it*, on its own: no extraction, no remesh, no new Part. The deformation is the built-in **Balloon** (Deform), applied only where you painted.

**Prerequisites.** SculptForge 0.13.8+ with **Enable Python scripts** on (Preferences > Scripts). The script lives in your Scripts folder (`E:\localsculpt\Scripts\balloon_it.py`); it is listed under **File > Script**.

## Basic workflow

1. Select the Part you want to reshape (it becomes the active Part).
2. Switch to the **Mask** brush and paint the area to inflate (Ctrl+click to invert the mask).
3. Open the **Balloon It** panel (My Panel) or press **Balloon !** on the top shelf.
4. Set the amount, or press one of the preset buttons, and the masked area moves.

The script prints what it did in the console, with the mask count and the Part name.

## Panel controls

| Control | Meaning |
|---|---|
| Balloon amount (0 to 100) | Value sent to the Balloon deformation: 0 does nothing, 100 fills the masked area out the most. The default is 80. |
| Invert the mask before ballooning | Tick it to balloon everything that is *not* painted: the mask is inverted right before the deformation. Off by default. |
| Balloon ! | Applies the slider's amount to the masked area, then clears the mask. |
| Preset buttons 0 … 100 | Eleven buttons in steps of 10. Each applies its own value as it is — pressing the same button twice applies it twice. **0** changes nothing and keeps the mask. |

## Amount

- **100** fills the masked area out the most, **20** barely nudges it, **0** does nothing at all (the mask stays, so nothing is lost).
- The Balloon deformation only inflates: there is no negative value. To let air out, inflate and then use **Deform > Smooth**, or mask the other side and inflate it.
- The value is clamped to 0…100; decimals are rounded to the nearest integer.
- Each press (button, preset or **Balloon !**) is **one undo step** (Ctrl+Z).

## Invert mask

Tick **Invert the mask before ballooning** when you want to work around the painted area instead of on it: you paint the part to keep, and the balloon grows the rest. The inversion happens only if a mask exists; the checkbox is read at the moment you press, so leaving it ticked affects every following press.

## Notes

- **A mask is required.** With no mask the script prints *“no mask on the active Part”* and does nothing — paint first, then press again.
- The mask is **cleared after a successful balloon**, so you can start a new area straight away. Value **0** is the exception: nothing moves and the mask stays.
- Hidden faces and open borders are preserved by the deformation itself; masked vertices move in proportion to their mask value (a soft mask gives a soft blend at the border).
- If the Part carries **subdivision levels**, the balloon acts on the current level.
- The result is baked into the mesh: it is not a modifier you can dial back later, only Ctrl+Z.

## Troubleshooting

- *“no mask on the active Part”* — paint a mask, or invert the current one with Ctrl+click.
- *“inverting the mask emptied it”* — the mask covers the whole Part, so there is nothing left once inverted; unpaint a little, or untick the box.
- *“deform_balloon skipped: … nothing moved (is everything masked?)”* — the mask covers the whole Part, so the Balloon has no free geometry to move. Leave the outline or an opening unmasked, or use **Mask > Invert** and reshape the rest.
- *“the scene is empty”* — no Part in the scene; create one first (or select one).
- Nothing visible after a small value? **20** on a dense, high-resolution Part is subtle: go up to **60** or **80**, or use **Deform > Smooth** afterwards to even out the border.
