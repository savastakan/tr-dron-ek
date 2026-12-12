# Live Trial in ArduCopter SITL

> 🇹🇷 Türkçe: [sitl-kullanim.md](sitl-kullanim.md)

Type a Turkish command → `Kural-v3` parses it into a plan → the plan is sent via pymavlink to the vehicle in ArduCopter SITL.

![SITL demo flight](img/sitl_demo.png)

*Default scenario of `sitl/demo_ucus.py` (ArduCopter 4.7.3 SITL, ×5 speed-up). For "iskeleye **inmeden** fotoğraf çek" (photograph *without* landing at the pier) the vehicle stays airborne; for "iskeleye **inince** fotoğraf çek" (photograph *once landed* at the pier) it flies to the pier, lands, then shoots. "kuşa uç" is rejected (`eksik_arguman`) and no command reaches the vehicle.*

## 1. Building the SITL binary

The ArduCopter SITL binary is not in the repository (GPLv3). The version used for flight validation is recorded in `sitl/git-version.txt` (`Copter-4.7.3`). On Linux, or in WSL2 (Ubuntu) on Windows:

```bash
git clone --depth 1 --branch Copter-4.7.3 https://github.com/ArduPilot/ardupilot
cd ardupilot && git submodule update --init --recursive --depth 1
pip install empy==3.3.4 future pexpect
./waf configure --board sitl
./waf copter                       # ~5 min on 2 cores
cp build/sitl/bin/arducopter /path/to/tr-dron-ek/sitl/
```

On native Windows, the `ArduCopter.exe` that Mission Planner downloads for simulation also works; pass its path with `--ikili` or the `TRDRONEK_SITL` environment variable.

## 2. Install

```bash
cd tr-dron-ek
pip install -e . pymavlink
```

## 3. Interactive flight (`sitl/canli.py`)

```bash
PYTHONPATH=src python sitl/canli.py
```

SITL starts, the vehicle becomes ready in ~30 s (EKF/GPS) and a `>` prompt appears. The vehicle starts on the ground, so the first command should be a take-off. All commands run in the same flight. Type `çık` or an empty line to quit.

```
> 10 metreye kalk
> kuleye 5 metre yaklaş
> binaya bak ve 3 fotoğraf çek
> 90 derece sağa dön
> eve dön
```

| Option | Description |
|---|---|
| `--komut "…"` (repeatable) | Run the commands in order, then exit (non-interactive) |
| `--ikili PATH` | SITL binary (default `TRDRONEK_SITL`, else `sitl/arducopter`) |
| `--ornek N` | SITL instance; MAVLink TCP `5760+10·N` (default N=1 → 5770) |
| `--fg` | FlightGear view (UDP `5503+10·N`) |

Place names come from `SAHNE` in `sitl/yurutucu.py` plus the lexicon `src/trdronek/taban/yerler_pilot.txt`, laid out on 38 m / 58 m rings inside the 150 m fence (58 places); the list is printed at start-up.

## 4. Demo flight and plot (`sitl/demo_ucus.py`)

```bash
PYTHONPATH=src python sitl/demo_ucus.py --hizlandirma 5 --png docs/img/sitl_demo.png
```

Same flow as `canli.py`, plus speed-up, a telemetry track in `sitl/calisma/demo_iz.json`, and an optional top-view + altitude plot (`--png`, needs matplotlib).

## Note: multi-photo interval

ArduPilot rejects `MAV_CMD_IMAGE_START_CAPTURE` with count > 1 and a 0 s interval (`AP_Camera::take_multiple_pictures`). The parser emits `aralik_s: null` for commands like "3 fotoğraf çek"; the executor now sends a 1 s interval in that case (`sitl/yurutucu.py`, `foto`). Before this fix such commands produced no photos in SITL; earlier runs in `sitl/sonuclar/` only tested multi-photo with `aralik_s: 1`.
