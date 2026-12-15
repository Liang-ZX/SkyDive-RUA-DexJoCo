# From CUA to RUA: SkyDive × DexJoCo

> Can a computer-use agent control dexterous robotic hands in real time?

**English** · [简体中文](README.zh-CN.md) · [SkyDive prompts](Skydive.md) · [Task gallery](#task-gallery)

Our first **dexterous manipulation playground for SkyDive**. A computer-use agent can watch a browser window, move a robot wrist, and coordinate four fingers using the same keys a human operator uses. SkyDive runs separately. You can try the entire playground by hand.

![The right Allegro hand holding a yellow peg in the four-view Dex RUA interface](preview.png)

*Task 9, seed 0. A scripted sequence of ordinary key presses lifts the peg. Insertion is still ahead.*

## What makes a grasp work?

A yellow contact dot can mean the finger touched the table. To check a grasp, lift a few millimeters and watch whether the object follows in two views. **Physics keeps running while the agent thinks.** A loose grip can slip between observations.

The interface exposes six wrist axes, four coordinated grasp presets, and individual finger adjustments. Each Allegro hand has 16 joints. Choose a grasp, adjust how far the fingers close, then fine-tune the finger that needs it. The app converts those commands into DexJoCo's 23-value single-arm or 46-value dual-arm actions.

## Quick start

Use a Linux host with Bash, Git, [uv](https://docs.astral.sh/uv/), Python 3.12 and a working EGL driver. The browser can run on another machine. No demonstration dataset is required.

Run these commands from the repository root.

```bash
./setup.sh
./run.sh
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765). Setup fetches a pinned [DexJoCo 1 checkout](https://github.com/brave-eai/dexjoco/tree/1f877edf4ff00e5ae6ab2afc1083e0e8db01ad6a) into `DexJoCo/` and installs the simulation and test dependencies into `.venv312/`. It leaves an existing modified checkout untouched and stops if the revision or working tree differs.

### Try the peg lift

1. Start with **9 · Dual · Assembly** and seed 0. Press **Shift+R** and confirm to start a fresh episode.
2. Press **H** for fingertip views, then **Shift+D** to run the lift demo. Press **Shift+D** again to stop the sequence. Physics continues.
3. Press **4** for fine control. Tap **E** to lift 10 mm. Watch the right fingertips and the overhead view. Use **P** to undo the last physical command.
4. Click **Save trace** before switching tasks. To try the same exercise with an agent, use the [lift exercise](Skydive.md#practice). For the full goal, use the [assembly prompt](Skydive.md#task-9).

<details>
<summary><strong>Remote Linux host and local browser</strong></summary>

On the host, run `./setup.sh` once. Start the server with `./run.sh` or use `./start.sh` to keep it running in tmux. The latter requires tmux and curl. Stop the background session with `tmux kill-session -t '=dex-rua'`.

On your laptop, replace `user@host` with the SSH destination. Add `-p PORT` if needed.

```bash
ssh -o ExitOnForwardFailure=yes -N -L 127.0.0.1:8765:127.0.0.1:8765 user@host
```

Keep the terminal open. If local port 8765 is in use, forward `127.0.0.1:8766:127.0.0.1:8765` and open [localhost:8766](http://127.0.0.1:8766). The server binds to loopback. All connected tabs share one simulation, so use one controller at a time.

On macOS or Linux with SSH keys, the optional launcher starts the remote service, forwards the port and opens a browser. Use an SSH alias for a custom port. The default remote directory is `~/SkyDive-RUA-DexJoCo`. Pass an absolute path without spaces as the second argument to override it.

```bash
bash DexRUA.command my-ssh-alias
```

</details>

## Record a run locally

Click **Record** beside **Save trace**, or press **Shift+V**. A red stop button shows the elapsed time. Click it or press **Shift+V** again to download the silent video to your browser’s download folder. Use **Download again** if the first download was blocked.

The video includes the camera views, control panel, hand status and key history. It excludes other windows, browser chrome and the desktop. Encoding happens in the browser, with MP4 preferred and WebM as a fallback. Keep the tab visible and stop recording before reloading or closing it. Long recordings use browser memory. For a JSON action log, use **Save trace** separately.

## Controls

Focus the page and tap a key once per command. Holding it down does not repeat the action. The buttons show matching shortcuts.

| Keys | Action |
| --- | --- |
| `[` / `]` | Previous / next task. Switching clears the trace and undo history. |
| `1` / `2` / `3` | Left / right / both hands. Single-arm tasks use the right hand. |
| `4` / `5` / `6` | Fine / medium / coarse. Translation 10 / 30 / 100 mm, rotation 5 / 15 / 30°, curl 5 / 20 / 50 percentage points, finger trim 0.1 / 0.3 / 0.5 rad. |
| `W S A D` / `Q E` | Up, down, left, right in the overhead view / lower, raise in world coordinates. |
| `J L` / `K I` / `U O` | Negative / positive roll, pitch and yaw about the wrist. |
| `M` | Toggle world and wrist coordinates for translation and rotation. |
| `7` / `8` / `9` / `0` | Pinch / tripod / wrap / hook. Each starts at 35% curl and clears finger adjustments. |
| `X` / `Z` / `Y` | Curl / loosen / fully open. |
| `C V B N` | Select index, middle, ring or thumb. |
| `F G` / `R T` | Extend / flex the selected finger, or decrease / increase its base angle. |
| `H` / `Tab` / `Esc` | Toggle fingertip views / cycle enlarged cameras / return to the grid. |
| `Space` / `P` | Stop the demo and hold the target / undo a physical command, up to 100 commands. |
| `Shift+R` / `Shift+D` | Reset with the same seed / toggle the seed-0 assembly demo. |

**Reading the display.** Δ shows the position and orientation errors between the target and measured wrist pose. Commands accumulate, so let a shrinking error settle before making another large move. The curl percentage is a command. The finger bars estimate actual bending.

## Task gallery

Select a task from the menu or start one directly with `./run.sh --task click_mouse --seed 1`. Click a task name for its full screenshot.

| ID | Task | Goal |
| --- | --- | --- |
| 0 | [water_plant](previews/water_plant.png) | Water the plant. |
| 1 | [fold_glasses](previews/fold_glasses.png) | Fold the glasses and put them in the case. |
| 2 | [click_mouse](previews/click_mouse.png) | Move the mouse onto the purple pad and left-click. |
| 3 | [pinch_tongs](previews/pinch_tongs.png) | Lift the tongs and squeeze them three times. |
| 4 | [pick_bucket](previews/pick_bucket.png) | Put the boxed food inside the bucket and lift it. |
| 5 | [hammer_nail](previews/hammer_nail.png) | Drive the nail into the board. |
| 6 | [bimanual_microwave_cook](previews/bimanual_microwave_cook.png) | Load the microwave, close the door and start it. |
| 7 | [bimanual_unlock_ipad](previews/bimanual_unlock_ipad.png) | Hold the tablet and enter 123. |
| 8 | [bimanual_hanoi](previews/bimanual_hanoi.png) | Complete the final two Hanoi moves. |
| 9 | [bimanual_assembly](previews/bimanual_assembly.png) | Hold the socket and insert the peg. |
| 10 | [bimanual_photograph](previews/bimanual_photograph.png) | Aim the camera at the logo and press the shutter. |

## Timing, traces and evaluation

- **Timing.** The control loop targets 50 Hz. The displayed FPS measures browser updates. Rendering and network latency affect how quickly the agent sees a change. Use `./run.sh --fast` to simplify the display meshes only. The default keeps the original meshes.
- **Episodes.** All 11 tasks run without a step or time limit. The clock shows elapsed simulation time. Required contacts and hold durations still apply. If a task rule triggers **Failed**, press **Shift+R** to retry. Only **Success** confirms completion.
- **Traces.** Save trace downloads JSON containing the task, seed, key sequence, simulation ticks for each key, control interval and outcome. Undo rewinds the current trace. A space is a valid key.
- **Scope.** This is an independent browser interface. The controller uses the upstream Gymnasium environments in headless mode. The app adds camera views and undo. The in-scene camera screen in Photograph stays inactive in this mode. The scripted lift demonstrates a partial task. No end-to-end SkyDive success rate or benchmark score is claimed.

## Verification and credits

Run `./verify.sh` to check the upstream revision, task registry, controller and selected upstream tests for all 11 tasks. To exercise switching, use a separate server because the test resets its session.

```bash
# Terminal 1
./run.sh --port 8766
# Terminal 2
.venv312/bin/python test_switch.py --port 8766
```

Built on [DexJoCo](https://github.com/brave-eai/dexjoco) and [MuJoCo](https://github.com/google-deepmind/mujoco). The environments, robot models and task definitions come from the separate DexJoCo checkout. See the [DexJoCo license](LICENSE.DexJoCo) for upstream attribution.
