# Timeline Reader — short user manual

**What it does.** Timeline Reader shows the active branch of the Sculpt Timeline from its first step, then moves the cursor forward one step at a time at a pace you choose, and stops on the last step. It only *shows* past steps: nothing is sculpted, nothing is undone, and the history is left as it is.

**Prerequisites.** SculptForge 0.16+ with **Enable Python scripts** on (Preferences > Scripts). The script lives in your Scripts folder (`E:\localsculpt\Scripts\timeline_reader.py`); it is listed under **File > Script**.

## Basic workflow

1. Sculpt something so the branch has steps (the Timeline panel shows the count, e.g. *5 steps*).
2. Open the **Timeline Reader** panel (My Panel), or press **Read the Timeline** on the top shelf, or use the F3 command palette.
3. Set **Time between two steps** (0.1 to 1 second) and press **Read the Timeline**.
4. The cursor jumps to **step 0** and then advances one step per interval; it stops by itself on the last step.

The console says what it is doing: `step 0 shown, then one step every 0.50 s, up to step 5`, then `last step (5) shown.`

## Panel controls

| Control | Meaning |
|---|---|
| Time between two steps (0.1 to 1 second) | How long each step stays on screen, in seconds. The default is **0.5**. |
| Read the Timeline | Jumps to step 0 and starts stepping forward. Pressing it again **restarts** from step 0. |
| Stop Reading | Stops where the cursor is; the Timeline keeps showing the step it reached. |

## Reading pace

- **1.0 s** is comfortable to watch and to talk over; **0.1 s** is near-instant, useful to replay a whole branch quickly.
- The value is clamped to **0.1 … 1** second, and the timer floor is 10 ms, so nothing faster than 0.1 s is possible.
- The pace is read **once**, when you press; change the slider and press again to take the new value.
- The wait is measured from the moment the previous step was shown, so a dense mesh that takes a while to redraw adds its own lag on top.

## What "step" means

The reader counts the steps of the **active branch** exactly as the Timeline reports them: `Timeline: 5 steps on the active branch, at step 5`. Valid indices are `0 … number of steps`, so a 5-step branch is read as 6 pictures (the state before the first edit, then each edit).

- Only the **active branch** is read; other branches and checkpoints are ignored.
- Showing a step does not truncate the history: you can go back to the last step and keep sculpting, or jump elsewhere in the Timeline afterwards.
- If your branch has **0 steps**, the reader says `the branch has no steps to read` and does nothing.

## Notes

- **Safe to leave running.** No deformation, no undo step, no mask change: the reader only calls `timeline_seek`.
- **One reader at a time.** Pressing *Read the Timeline* while it runs cancels the previous timer first, then starts again from step 0.
- The running timer is stored on the `sculptforge` module (`sf._timeline_reader_state`), so **re-running the script file** during a reading stops the old timer instead of leaving two readers fighting.
- A reading that reaches the last step **stops itself** and clears its timer; nothing keeps ticking in the background.
- The script also works from the Python console: load the file, then call `read(0.5)`, `read(1.0)`, `stop()`. `timeValue` holds the pace in seconds.

## Troubleshooting

- *"the branch has no steps to read"* — the active branch is empty (or the Timeline is empty). Sculpt or run a few commands first, then press again.
- *"the Timeline cannot be read"* — the `timeline_info` command failed; the Timeline panel is the reference. Reload the script and try again.
- *"step N cannot be shown"* — the branch changed while reading (undo, branch switch, scene reload). The reader stops itself when that happens; press again on the current branch.
- The cursor moves but the model does not change? Adjacent steps can look identical — an edit that moved the camera, the brush, a mask or a Part looks the same in the viewport. Check the **Timeline panel** rather than the model.
- It does not move at all? Check that **Enable Python scripts** is on and that the console printed `step 0 shown, then one step every …`; if the console printed that but the cursor froze, the timer is not running — reload the script (`File > Script > Timeline Reader`) and press once more.
- **Testing note.** Confirmed in the normal windowed app (SculptForge 0.16.8, script loaded from the Console): the cursor jumps to step 0, advances at the chosen pace and stops on the last step by itself. The `--ui-test` / `--ui-record` harness loops, on the other hand, do **not** pump `sf.ui.timer` callbacks: a reading started there jumps to step 0 and then stays put. That is a property of the harness, not of the script.
