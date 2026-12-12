# Py screen cast — short user manual

**What it does.** Py screen cast records the SculptForge window to a video with *pyscreenrecorder* (mss), and it can **read the Timeline on camera**. The two are coupled on purpose: **Read the Timeline** starts the recording *and* the reading, and **Stop Reading** stops both — one press for a clean clip of a branch replaying itself from step 0 to its last step.

**Prerequisites.** SculptForge 0.13.8+ with **Enable Python scripts** on (Preferences > Scripts), and the recording libraries in the app's Python: `pyscreenrecorder`. The script lives in your Scripts folder (`E:\localsculpt\Scripts\pyscreencaster.py`); it is listed under **File > Script**.

## Basic workflow

1. Set the output folder once: **Choose save folder** (it defaults to your Desktop).
2. To record by hand: press **Record**, sculpt or navigate, then **Stop**. The console names the file it wrote.
3. To record a Timeline replay: sculpt something so the branch has steps, set **Time between two steps**, then press **Read the Timeline**. The video starts, the cursor jumps to step 0 and advances one step per interval; on the last step the reader stops itself **and stops the video**.
4. Press **Stop Reading** at any moment to stop both the reader and the recording.

## Panel controls

| Control | Meaning |
|---|---|
| Choose folder | Folder picker; videos are saved there. |
| Open folder | Opens the save folder in Explorer. |
| Record | Starts the screen recording at **FRAMERATE** frames per second. |
| Stop | Stops the recording and writes the video file. |
| Time between two steps (0.1 to 1 second) | Pace of the Timeline reading, in seconds. The default is **0.5**. |
| Read the Timeline | Starts the recording, jumps to step 0 and steps forward at that pace. |
| Stop Reading | Stops the reader and the recording it runs with. |

## Recording

- The clip is the **SculptForge window**, not the whole desktop, and it is recorded on the monitor the window sits on.
- **FRAMERATE** (default 30) is set at the top of the script; edit it there and reload the script.
- The file name carries a timestamp, and the format follows the extension you get from the recorder.
- **Record** while already recording does nothing (`already recording`), so a double press cannot start two writers on one file.

## Reading pace

- **1.0 s** is comfortable to watch and to talk over; **0.1 s** is near-instant, useful to replay a whole branch quickly.
- The value is clamped to **0.1 – 1** second and read **once**, when you press; change the slider and press again to take the new value.
- The slider value is the only thing shared between the two halves: recording keeps its own frame rate.

## Who owns the recording

- If **Read the Timeline** is the press that started the video, the reader **owns** it: reaching the last step, a failed seek, a failed timer or a reload of the script stops that video, so a replay never leaves the recorder running behind it.
- If you were **already recording by hand** when you press *Read the Timeline*, that recording is left alone: the reader reads, and on the last step it stops only itself. Press **Stop** to end your own recording.
- **Stop Reading** always stops the video, whichever press started it.

## Notes

- **Safe to leave running.** The reading only calls `timeline_seek`: no deformation, no undo step, no mask change.
- **One reader at a time.** Pressing *Read the Timeline* while it runs cancels the previous timer and restarts from step 0.
- The running timer and the ownership flag live on the `sculptforge` module (`sf._pyscreencaster_reader`), so re-running the script file mid-reading stops the old timer instead of leaving two readers fighting.
- From the Python console: `_start_recording()`, `_stop_recording()`, `read(0.5)`, `stop()`. `timeValue` holds the pace in seconds.
- The **Timeline Reader** script is the same reading on its own, with no recording.

## Troubleshooting

- *"pyscreenrecorder is not installed"* — the app's `site-packages` has no library; install it from the Scripts folder's `site-packages` and reload the script.
- *"the branch has no steps to read"* — the active branch is empty. Sculpt or run a few commands first. Nothing was recorded, because the read failed before it started.
- *"the Timeline cannot be read"* / *"step N cannot be shown"* — the Timeline panel is the reference; the branch may have changed (undo, branch switch, scene reload). The reader stops itself and releases the recording when that happens.
- *Record pressed but no file* — check the console for the recorder's error, and check **Enable Python scripts** is on.
- *The video is black or empty* — the recorder captures the window; make sure SculptForge is visible and not minimised while recording.
- **Testing note.** Verified in the normal windowed app: the buttons exist, the reading runs at the chosen pace and stops on the last step. The `--ui-test` / `--ui-record` harness runs with isolated settings, so its `site-packages` is empty (no `pyscreenrecorder`) and it does **not** pump `sf.ui.timer` callbacks: a reading started there jumps to step 0 and stays put, and recording reports the missing library. That is a property of the harness, not of the script.
