# Balloon It — short user manual

**What it does.** Balloon It inflates the masked area of the active Part — or pulls it in when **Invert values** is ticked — then clears the mask. It is the Balloon part of *Blob it*, on its own: no extraction, no remesh, no new Part. The deformation is the built-in **Balloon** (Deform), applied where you painted; **with no mask it applies to the whole mesh**, so a plain unmasked Part inflates or deflates as a whole.

**Prerequisites.** SculptForge 0.13.8+ with **Enable Python scripts** on (Preferences > Scripts). The script lives in your Scripts folder (`E:\localsculpt\Scripts\balloon_it.py`); it is listed under **File > Script**.

## Basic workflow

1. Select the Part you want to reshape (it becomes the active Part).
2. Optionally switch to the **Mask** brush and paint the area you want to leave alone — **Invert the mask** is ticked by default, so the balloon works on everything else. Untick it if you would rather paint the area to move. **No painting at all is fine:** the balloon then works on the whole mesh.
3. Open the **Balloon It** panel (My Panel) or press **Balloon !** on the top shelf.
4. Set the amount, or press one of the preset buttons, and the area moves — out, or in with **Invert values**.

The script prints what it did in the console, with the mask count and the Part name; on an unmasked Part it says that the whole mesh is ballooned.

## Panel controls

| Control | Meaning |
|---|---|
| Balloon amount (0 to 100) | Value sent to the Balloon deformation: 0 does nothing, 100 fills the masked area out the most. The default is 80. |
| Invert the mask before ballooning | Tick it to balloon everything that is *not* painted: the mask is inverted right before the deformation. **On by default.** Ignored when there is no mask. |
| Invert values (deflate instead of inflate) | Tick it to send the amount with the opposite sign: the same 0…100 range then pulls the surface in instead of pushing it out. Off by default. |
| Balloon ! | Applies the slider's amount to the masked area (to the whole mesh when there is no mask), then clears the mask. |
| Preset buttons 0 … 100 | Eleven buttons in steps of 10. Each applies its own value as it is — pressing the same button twice applies it twice. **0** changes nothing and keeps the mask. |

## Amount

- **100** fills the masked area out the most, **20** barely nudges it, **0** does nothing at all (the mask stays, so nothing is lost).
- With **Invert values** ticked, the same scale works the other way: **100** pulls the masked area in the most. The slider stays positive; the sign is flipped for you.
- The value is clamped to 0…100; decimals are rounded to the nearest integer.
- Each press (button, preset or **Balloon !**) is **one undo step** (Ctrl+Z).

## Invert mask

Tick **Invert the mask before ballooning** when you want to work around the painted area instead of on it: you paint the part to keep, and the balloon grows the rest. The inversion happens only if a mask exists; with no mask the box does nothing and the whole mesh is ballooned. The checkbox is read at the moment you press, so leaving it ticked affects every following press. It is **ticked by default**, which is the usual case: you paint the area to protect and the balloon works on the rest.

## Invert values

Tick **Invert values (deflate instead of inflate)** to swap the direction of the deformation. The amount is then sent negative, so **Balloon !** and every preset pull the masked area towards the inside — useful to hollow a shape, to sink a detail, or to correct a balloon that went too far without starting over. The box is read at the moment you press, so you can flip it between two presses; it is off by default.

Combined with **Invert the mask**, both flips add up: the mask is inverted first, then the inverted amount deflates the unpainted area.

## Notes

- **A mask is optional.** With no mask the balloon is applied to the whole mesh, which is handy to inflate or deflate a Part in one press. Nothing is inverted in that case, and nothing has to be cleared.
- The mask is **cleared after a successful balloon**, so you can start a new area straight away. Value **0** is the exception: nothing moves and the mask stays.
- If inverting the mask leaves it empty (the mask covered the whole Part), the balloon is applied to the whole mesh, and the console says so.
- Hidden faces and open borders are preserved by the deformation itself; masked vertices move in proportion to their mask value (a soft mask gives a soft blend at the border).
- If the Part carries **subdivision levels**, the balloon acts on the current level.
- The result is baked into the mesh: it is not a modifier you can dial back later, only Ctrl+Z.

## Troubleshooting

- *“no mask on … the balloon applies to the whole mesh”* — that is the normal fallback, not an error: the whole Part was inflated. Paint a mask if you only want a region to move.
- *“inverting the mask emptied it” / “the mask covered the whole Part, so it is now empty”* — the mask covered the whole Part, so there is nothing left once inverted; the balloon then works on the whole mesh. Unpaint a little, or untick the box, to keep a region.
- *“deform_balloon skipped: … nothing moved (is everything masked?)”* — the mask covers the whole Part, so the Balloon has no free geometry to move. Leave the outline or an opening unmasked, or use **Mask > Invert** and reshape the rest.
- *“the scene is empty”* — no Part in the scene; create one first (or select one).
- The surface sinks instead of growing? **Invert values** is still ticked — untick it, or keep it on purpose.
- The surface grew when you wanted a hollow? Tick **Invert values**, then press again.
- **Invert values** only flips the balloon: the mask handling is unchanged (it is still cleared after a successful press).
- Nothing visible after a small value? **20** on a dense, high-resolution Part is subtle: go up to **60** or **80**, or use **Deform > Smooth** afterwards to even out the border.
