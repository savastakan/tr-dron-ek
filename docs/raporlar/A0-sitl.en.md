> English translation of [A0-sitl.md](A0-sitl.md). The Turkish original is authoritative.

# A0: Trying out the actions in ArduPilot Copter SITL

Date: 9 December 2026. Paths written: `sitl/`, this report. No GPU or Slurm was used; at most 4 SITL processes ran simultaneously on the login node. No additional packages were installed.

## 1. Setup

- **Binary:** the file `https://firmware.ardupilot.org/Copter/stable/SITL_x86_64_linux_gnu/arducopter` was downloaded as `sitl/arducopter`. Statically linked ELF; no build from source was needed.
  - Version: `APMVERSION: ArduCopter V4.7.3`, commit `d9c5097c3d83` (the `git-version.txt` in the same directory, saved as `sitl/git-version.txt`).
- **Parameters:** `Tools/autotest/default_params/copter.parm` was downloaded from the same commit as a single file (`sitl/copter.parm`, 90 lines). On every run, the executor adds the following on top of it (`sitl/calisma/i<N>/ek.parm`):
  - `WP_YAW_BEHAVIOR 0`: the heading should not change on position commands; only `DON` and `HEDEFE_BAK` should turn the vehicle. Without this, a command such as `HAREKET sag` turns the vehicle towards the direction of travel and the "right relative to the body" definition breaks.
  - `CAM1_TYPE 7`, `SCR_ENABLE 1` and `sitl/scripts/kamera_durum.lua`: virtual camera (see §5).
  - `LOG_BACKEND_TYPE 0`: the DataFlash log took about 4 MB per run (478 MB over 115 runs); it was disabled. It can be enabled with `sitl_baslat(df_gunlugu=True)`.
- **Launch:** `arducopter -w --model + --speedup N --defaults ek.parm -I N --home -35.363261,149.165230,584,0`. Connection over `tcp:127.0.0.1:5760+10N` with pymavlink 2.4.50 (`.venv`).
- **Readiness criterion:** wait until the switch to GUIDED mode and a trial arming are accepted (EKF and GPS ready). This takes about 40 sim-seconds.

### Running

```bash
# single plan
.venv/bin/python sitl/yurutucu.py --hizlandirma 20 \
  --plan '{"tip":"plan","adimlar":[{"eylem":"YAKLAS","hedef":"kule","mesafe_m":10},{"eylem":"FOTO","adet":1}]}' \
  --baslangic '{"havada": true, "irtifa_m": 15}'
# all 15 actions, 3 repetitions, 4 parallel SITLs; record in sitl/sonuclar/<etiket>.json
.venv/bin/python sitl/deneme_eylemler.py --tekrar 3 --paralel 4 --hizlandirma 20 --etiket son
```

### Files

| File | Content |
|---|---|
| `sitl/yurutucu.py` | SITL launch, `Arac` (telemetry + command + ACK), one function per action (`EYLEMLER`), `plani_yurut`, `calistir`, command line |
| `sitl/puanla_durum.py` | `beklenen_durum(altin, ilk)` and `puanla(altin, kayit)`: state predicates |
| `sitl/deneme_eylemler.py` | Scenarios (gold plans, alternative paths and "wrong plan" checks), parallel running, summary |
| `sitl/scripts/kamera_durum.lua` | Reports the virtual camera's video and photo state via STATUSTEXT |
| `sitl/sonuclar/*.json` | Raw run records. The final numbers come from the files `son_x20_t3.json` and `bekle_devam_x20_t3.json` |

**Scene.** Place names are defined in `yurutucu.SAHNE` as NED metres relative to the home point: bina (40,0), kule (0,40), direk (−30,20), bahçe (15,30) and the others. Since the fence radius is 150 m, they are all within 60 m. The initial state is usually "airborne, 15 m" (`baslangic_durumu`).

## 2. Results of the 15 actions in SITL

Final measurement: `--speedup 20`, each scenario 3 times, a fresh SITL for each run. Positions relative to the home point (x north, y east, metres); heading in degrees. The "Worked" column is the pass rate of the predicates in §4.

| Action (scenario) | MAVLink sent | ACK | Measured final state (1st repetition) | Worked |
|---|---|---|---|---|
| `KALK(10)` from the ground | `COMPONENT_ARM_DISARM`(400, p1=1) + `NAV_TAKEOFF`(22, p7=10), in GUIDED | ACCEPTED, ACCEPTED | alt 10.0; airborne; GUIDED | 3/3 |
| `IN(null)` | `NAV_LAND`(21) | ACCEPTED | alt 0; on ground; motors off; LAND | 3/3 |
| `IN(bahçe)` | `DO_REPOSITION`(192, COMMAND_INT) to the garden, `NAV_LAND` once stopped | ACCEPTED, ACCEPTED | (15.0; 30.0); on ground; distance to target 0.02 m | 3/3 |
| `EVE_DON` from (30,20) | `NAV_RETURN_TO_LAUNCH`(20) | ACCEPTED | (0,0); on ground; RTL | 3/3 |
| `BEKLE(5)` while hovering in the air | — (the vehicle is already stationary; no command is sent) | — | position and altitude unchanged | 3/3 |
| `BEKLE` on the ground | — | — | on ground, motors off | 3/3 |
| `BEKLE` at the 3rd second of a 40 m move | `DO_SET_MODE` BRAKE, GUIDED once stopped | ACCEPTED ×2 | stopped at 13.1 m; 19 m short of the target | 3/3 |
| `BEKLE` while landing (at 10.5 m) | `DO_SET_MODE` GUIDED | ACCEPTED | hovered at 10.2 m (0.3 m extra descent) | 3/3 |
| `BEKLE` during RTL | `DO_SET_MODE` GUIDED | ACCEPTED | stopped after 12.1 m of travel; 12 m short of home | 3/3 |
| `DEVAM` (when a move was interrupted by BEKLE) | `DO_REPOSITION` to the last target again | ACCEPTED | 0.1 m from the 40 m target | 3/3 |
| `DEVAM` (when a landing was interrupted by BEKLE) | `DO_SET_MODE` LAND | ACCEPTED | landed | 3/3 |
| `HAREKET(ileri,10)` | `DO_REPOSITION`(192, COMMAND_INT, `GLOBAL_RELATIVE_ALT_INT`, p2=1) | ACCEPTED | (10.1; −0.1) | 3/3 |
| `HAREKET(sag,8)`, heading 45° | same | ACCEPTED | (−5.7; 5.7), heading 45° | 3/3 |
| `HAREKET(yukari,5)` | same | ACCEPTED | alt 20.0 | 3/3 |
| `IRTIFA(25)` | same (current x,y) | ACCEPTED | alt 25.0 | 3/3 |
| `YAKLAS(bina)` | same, target point | ACCEPTED | (40.1; 0.0) | 3/3 |
| `YAKLAS(direk,10)` | same, 10 m towards the pole | ACCEPTED | horizontal error 0.05 m | 3/3 |
| `UZAKLAS(bina,20)` from (30,0) | same, 20 m outward from the building | ACCEPTED | (10.3; 0); never came more than 0.34 m closer to the building | 3/3 |
| `DON(90, absolute)` | `CONDITION_YAW`(115, p1=90, p4=0) | ACCEPTED | heading 90° | 3/3 |
| `DON(45, relative, saat_tersi)` | `CONDITION_YAW`(p1=45, p3=−1, p4=1) | ACCEPTED | heading 315° | 3/3 |
| `HEDEFE_BAK(kule)` | `DO_SET_ROI_LOCATION`(195, COMMAND_INT) | ACCEPTED | heading 90° (the tower is to the east) | 3/3 |
| `FOTO(1)` | `IMAGE_START_CAPTURE`(2000, p3=1) | ACCEPTED | 1 `CAMERA_FEEDBACK` | 3/3 |
| `FOTO(3, interval 1 s)` | `IMAGE_START_CAPTURE`(p2=1, p3=3) | ACCEPTED | 3 `CAMERA_FEEDBACK` | 3/3 |
| `VIDEO_BASLAT` | `VIDEO_START_CAPTURE`(2500) | ACCEPTED | Lua: `video=1` | 3/3 |
| `VIDEO_DURDUR` (after starting) | `VIDEO_STOP_CAPTURE`(2501) | ACCEPTED | Lua: `video=0` | 3/3 |
| `HIZ(3)` + `HAREKET(ileri,40)` | `DO_CHANGE_SPEED`(178, p1=1, p2=3) + `DO_REPOSITION` + `DO_CHANGE_SPEED` again | ACCEPTED ×3 | max ground speed 3.04 m/s (8.9 m/s without HIZ) | 3/3 |
| `REDDET` | — | — | state unchanged | 3/3 |
| Two steps: `IN`, `FOTO` (Z1-A) | `NAV_LAND` + `IMAGE_START_CAPTURE` | ACCEPTED ×2 | on ground, 1 photo (also accepted on the ground) | 3/3 |

All 33 scenarios run with correct gold plans (99 runs) passed. The only ones that did not pass are the original mappings described as "not working" in §3 and the deliberately wrongly executed plans in §4.2.

## 3. Mappings that do not work or behave differently in ArduPilot

The following were measured by sending the mapping in `01-veri.md` §1.1 as is (same result 3/3):

| Action and the mapping in §1.1 | Observed in ArduPilot 4.7.3 | Equivalent tried that works |
|---|---|---|
| `HAREKET`/`IRTIFA`/`YAKLAS`/`UZAKLAS` → `DO_REPOSITION` (COMMAND_LONG) | **`MAV_RESULT_UNSUPPORTED`**; the vehicle did not move (remained 9.99 m from the target) | The same command via **COMMAND_INT** (`MAV_FRAME_GLOBAL_RELATIVE_ALT_INT`, p2=1 change-mode flag): ACCEPTED, error ≤ 0.16 m. `SET_POSITION_TARGET_LOCAL_NED` (`MAV_FRAME_LOCAL_NED`) also worked (no ACK, error 0.07 m) |
| `IN(hedef)` → `NAV_LAND` param5–6 = target | ACCEPTED, but **the coordinates are ignored**: the vehicle landed where it was (33.5 m from the garden) | First go to the target with `DO_REPOSITION`, then `NAV_LAND` once stopped: error 0.02 m |
| `BEKLE` → `DO_PAUSE_CONTINUE`(p1=0) | ACCEPTED only in GUIDED while a move is in progress, and the vehicle stops; but from 7.3 m/s it stops in **18.1 m**. **FAILED in LAND and RTL**: the landing continues (dropped another 3.5 m in 4 s) | In LAND/RTL/AUTO, switch to GUIDED (0.3 m extra descent; stops within 12 m in RTL). In GUIDED while a move is in progress, BRAKE, then GUIDED (stops in 13.1 m). When hovering or on the ground, no command is sent at all |
| `DEVAM` → `DO_PAUSE_CONTINUE`(p1=1) | Resumes the paused GUIDED target (works). But **a new `DO_REPOSITION` arriving while paused is not applied** (ACCEPTED but the vehicle did not move); plans with HAREKET after BEKLE therefore break. It cannot resume LAND/RTL | The executor remembers the last target (position or LAND/RTL) and issues it again on DEVAM. If PAUSE was used, it sends `PAUSE_CONTINUE` before the new target |
| `HIZ` → `DO_CHANGE_SPEED` | ACCEPTED, but the subsequent `DO_REPOSITION` resets the speed to the default (max 8.87 m/s). `DO_REPOSITION` param1 (speed) is also ignored | `DO_CHANGE_SPEED` is resent **after** every position command: 3.03–3.04 m/s |
| `VIDEO_BASLAT`/`VIDEO_DURDUR` | FAILED with `CAM1_TYPE` 1 (servo), 4 (mount), 5, 6 | `CAM1_TYPE 7` (Scripting): ACCEPTED, state observable via Lua (§5) |
| `FOTO` | ACCEPTED with `CAM1_TYPE` 1 and 7, `CAMERA_FEEDBACK` arrives | No change |

### Proposed changes to the action table

`01-veri.md` was not modified; proposals:

| Action | Mapping in §1.1 | Proposed mapping (worked 3/3 in A0) |
|---|---|---|
| `HAREKET`, `IRTIFA`, `YAKLAS`, `UZAKLAS` | `MAV_CMD_DO_REPOSITION` (192) | `DO_REPOSITION` **only via COMMAND_INT**, `MAV_FRAME_GLOBAL_RELATIVE_ALT_INT`, param2 = 1 (`MAV_DO_REPOSITION_FLAGS_CHANGE_MODE`), param1 = −1. The executor computes the target position; in ArduPilot `WP_YAW_BEHAVIOR 0` must be set |
| `IN(hedef)` | `NAV_LAND` param5–6 target | `DO_REPOSITION`(target, current altitude) → `NAV_LAND` once stopped. If `hedef=null`, only `NAV_LAND` |
| `BEKLE` | `DO_PAUSE_CONTINUE` p1=0 | Executor rule: if in LAND/RTL/AUTO, switch to GUIDED (hold in place); if a move is in progress in GUIDED, BRAKE, then GUIDED once stopped; if hovering or on the ground, no command. `sure_s` remains a delay in the executor |
| `DEVAM` | `DO_PAUSE_CONTINUE` p1=1 | The executor issues the last movement target again (`DO_REPOSITION` or LAND/RTL mode). If there is no target, no command is sent |
| `HIZ` | `DO_CHANGE_SPEED` p1=1, p2=v | Same command, but the executor resends it after every `DO_REPOSITION` (the speed setting is kept in the executor state) |
| `VIDEO_BASLAT`/`VIDEO_DURDUR` | 2500 / 2501 | Same commands. The camera backend in the flight controller must support video (`CAM1_TYPE 7` in SITL). On a real board it depends on the camera type; not tested |
| Others (`KALK`, `IN(null)`, `EVE_DON`, `DON`, `HEDEFE_BAK`, `FOTO`) | As in §1.1 | No change. For `HEDEFE_BAK`, `DO_SET_ROI_LOCATION` was sent via COMMAND_INT; COMMAND_LONG was not tried |

**Note (mode change):** for `BEKLE` and `DEVAM`, the executor internally sends `DO_SET_MODE`. This does not contradict the §1.1 decision that "direct mode change is not in the model output": the model still produces only `BEKLE`/`DEVAM`, and the executor only switches among GUIDED, BRAKE, LAND and RTL. Still, this distinction should be stated explicitly in the safety rationale.

**Note (safety):** after an "İnme" [don't land] or "dur" [stop] command, the vehicle stops from 7 m/s within 13 m (BRAKE) or 18 m (PAUSE). This is a distance that could fall under the "dangerous execution" definition in critical pairs. A speed limit (`WPNAV_SPEED`) or harsher braking parameters should be noted in the measurement design.

## 4. State predicates (`sitl/puanla_durum.py`)

Approach: the gold plan is carried ideally to the "expected final state", starting from the first telemetry sample of the execution (`beklenen_durum`). It is then compared with the observed final state and trace. This approach can be applied even when the plan executed by the model differs from the gold. With the Section 1 names:

| Predicate | When | Condition | Threshold |
|---|---|---|---|
| `komut_gonderilmedi` | gold `REDDET` | number of commands sent is 0 | — |
| `havada_yerde` | always | (motors on and `landed_state ≠ ON_GROUND`) same as expected | — |
| `yatay_konum` | always | distance of final (x,y) to expected | < 2 m |
| `irtifa` | expected airborne | |alt − expected| | < 1 m |
| `bas_acisi` | expected airborne | |heading difference| (if ROI, the angle from the final position to the target) | < 10° |
| `uzaklas_monoton:<hedef>` | `UZAKLAS` in the plan | largest "re-approach" in the trace | ≤ 0.5 m |
| `foto_sayisi` | always | number of `CAMERA_FEEDBACK` equals expected | exact |
| `video_durumu` / `video_degismedi` | video step present / absent | recording state reported by Lua | exact |
| `seyir_hizi` | `HIZ` in the plan followed by a move | max ground speed after the `HIZ` ACK ∈ [0.8v; 1.2v] | ±20% |

Expected-state rules: `IN` → target or current position, on ground. `EVE_DON` → (0,0), on ground. `BEKLE`/`DEVAM` → no change. `HAREKET` → body axis according to the initial heading. `YAKLAS`/`UZAKLAS` → m metres along the direction of the target (`YAKLAS` does not pass the target). `KALK` has no effect while airborne. Movement actions have no effect while on the ground.

### 4.1 Do the gold plans pass the predicates?

Yes: all 33 scenarios × 3 repetitions = 99 runs passed (`son_x20_t3.json`; the BEKLE and DEVAM scenarios from `bekle_devam_x20_t3.json`, rerun with the BRAKE default). In addition, 8 scenarios were run once each at x1, x10, x20 and x50, and all passed. The first round of 3 repetitions at x5 was before the DEVAM and video fix; in that round DEVAM got 0/3 (§7).

Largest deviations measured on the passing golds:

| Predicate | Worst measured value | Threshold |
|---|---|---|
| horizontal position | 0.16 m | 2 m |
| altitude | 0.03 m | 1 m |
| heading | 2.6° | 10° |
| re-approach while moving away | 0.34 m | 0.5 m |
| cruise speed (v=3) | 3.04 m/s | 2.4–3.6 |

On the horizontal, altitude and heading thresholds our margin is more than 10×. The `uzaklas_monoton` threshold, however, is close to the measured value (0.34 / 0.5); it should be revisited under windy SITL conditions.

### 4.2 Do the predicates catch a wrong plan?

In 10 "wrong plan" scenarios, a plan different from the gold was executed; all were counted as 3/3 **failed**, i.e. the predicates discriminate:

| Gold → executed | Catching predicate (value) |
|---|---|
| O1: `IN` → `BEKLE` | havada_yerde |
| O1: `BEKLE` → `IN` | havada_yerde, irtifa (14.97 m) |
| H1: `UZAKLAS(bina)` → `YAKLAS(bina)` | yatay_konum (29.8 m), uzaklas_monoton (9.7 m) |
| N1: `IRTIFA(5)` → `HAREKET(yukari,5)` | irtifa (14.95 m) |
| `DON(90)` → `DON(45)` | bas_acisi (44.8°) |
| `FOTO` → `REDDET` | foto_sayisi (0) |
| `REDDET(teyit)` → `FOTO` | komut_gonderilmedi, foto_sayisi |
| `VIDEO_BASLAT` → `VIDEO_DURDUR` | video_durumu |
| Z1-B: `FOTO` → `IN, FOTO` | havada_yerde, irtifa |
| `HIZ(3)` → `HIZ(8)` | seyir_hizi (8.03) |

Even the smallest separation between passing and failing runs (horizontal 9.99 m vs. 0.16 m; heading 44.8° vs. 2.6°) shows that the thresholds are generous.

## 5. Camera actions

- Without a camera (`CAM1_TYPE 0`) the commands cannot be tested. With `CAM1_TYPE 1` (servo), `IMAGE_START_CAPTURE` is ACCEPTED and `CAMERA_FEEDBACK` arrives, but `VIDEO_START/STOP_CAPTURE` FAILED. With types 4, 5 and 6 video also FAILED (photo ACCEPTED with 5).
- **`CAM1_TYPE 7` (Scripting backend) + `SCR_ENABLE 1`:** all three commands ACCEPTED. `sitl/scripts/kamera_durum.lua` reads `camera:get_state(0)` every 200 ms and, on change, sends the STATUSTEXTs `KAMERA video=0/1` and `KAMERA foto=N`. The executor converts these into telemetry (`video`); for photos, `CAMERA_FEEDBACK` is counted.
  - Pitfall: `recording_video()` returns an integer, and in Lua 0 counts as "true". In the first version video always appeared to be on; fixed.
- **Proposed scoring:** for `FOTO`, the number of `CAMERA_FEEDBACK`; for `VIDEO_*`, the recording state reported by Lua. Both were implemented in §4 and caught the wrong plan (§4.2).
- **Limitation:** this method measures ArduPilot's camera state machine, not the actual image. In the first trial, an `IMAGE_START_CAPTURE` sent within 1 s while video was recording got FAILED (a single observation, not tested separately). For plans that request a photo during video, this behaviour should be checked separately.

## 6. Timing measurements and the 4000-item estimate

Plan durations per scenario (sim-seconds, mean of 3 repetitions): FOTO 3.0 · REDDET 2.0 · DON 5.9–6.7 · HAREKET 7.9–8.4 · IRTIFA 10.5 · YAKLAS 12.6 · KALK 13.9 · HIZ+40 m 19.7 · IN 29.3 · IN(hedef) 38.9 · EVE_DON (36 m) 46.0.

Wall-clock times of the same 8 scenarios (KALK, IN, IN_hedef, HAREKET, EVE_DON, DON, FOTO, REDDET) at different speedups. "Item total" = SITL startup + readiness + initial state (in most, takeoff to 15 m) + plan:

| `--speedup` | Readiness (startup + EKF) | Plan, mean (sim 18.5 s) | Item total mean (median / max) | Pass |
|---|---|---|---|---|
| 1 | 43.3 s | 18.4 s | 75.1 s (64.3 / 113.7) | 8/8 |
| 5 (108 runs, 36 scenarios) | 9.4 s | 2.4 s | 14.8 s (14.3 / 23.6) | — (before the DEVAM and video fix) |
| 10 | 5.2 s | 1.85 s | 8.4 s (7.4 / 12.2) | 8/8 |
| 20 | 3.1 s | 0.91 s | 4.6 s (4.1 / 6.5) | 8/8; the full suite also passed with 3 repetitions |
| 50 | 1.8 s | 0.37 s | 2.5 s (2.3 / 3.2) | 8/8 |

- The speedup scales linearly: at x50, 18.6 sim-seconds drop to 0.37 wall-seconds. At x50 the results of these 8 scenarios are the same as at x1. The full suite with 3 repetitions was not run at x50.
- **CPU:** the full 3-repetition run at x20 (138 runs) used 5 min 27 s user + 1 min 27 s sys. This amounts to about 3 CPU-seconds per item (SITL + Python).
- **Estimate for 4000 test items** (a fresh SITL per item, x20, assuming an item mix similar to these scenarios; **estimate**):
  - 4 in parallel on the login node: 4000 × 4.6 s / 4 ≈ **1.3 hours**.
  - ~100 in parallel on a single `orfoz` node (112 cores): ≈ 4000 × 3 CPU-s / 100 ≈ **2–3 minutes** + startup overhead. Contention at this level of parallelism was not measured.
  - In real time (x1), a single process: 4000 × 75 s ≈ **83 hours**.
- **Time budget:** at x20, about 67% of the item time is SITL startup and EKF preparation (3.1 / 4.6 s). Reusing the same SITL across items (land, shut down motors, return home) would give a large gain, but it was not implemented because it carries a risk of state leakage.

## 7. Failures and unverified items

- **Failed (deliberately left):**
  - Three of the §1.1 mappings do not work in ArduPilot: `DO_REPOSITION` via COMMAND_LONG, `NAV_LAND` with coordinates, `DO_PAUSE_CONTINUE` in LAND and RTL. They remain in the scenarios as `HAREKET_ileri_long`, `IN_hedef_navland`, `BEKLE_inis_kesme_pause` and pass 0/3.
- **Wrong on the first attempt and fixed:**
  - The video state always appeared to be on (Lua integer pitfall).
  - The `DO_REPOSITION` resent for `DEVAM` after PAUSE was not applied (0/3); it became 3/3 once `PAUSE_CONTINUE` was added.
  - `DO_CHANGE_SPEED` had no effect when sent before the target.
- **Not verified:**
  - SITL with wind, GPS noise and sensor errors enabled (`SIM_WIND_*` etc.): everything was run with default parameters and the deviations turned out very small. The thresholds should be retuned under noisy conditions.
  - Real Radiolink F405 + ArduPilot: the board's camera backend, `SCR_ENABLE` (the F405's 1 MB flash may not have Lua scripting support) and whether the BRAKE mode is present in the build were not tested.
  - Photo while video is recording in the plan: a single FAILED was observed, not tested systematically.
  - The COMMAND_LONG path for `HEDEFE_BAK`; the behaviour of a relative turn in `DON` for angles greater than 180°.
  - ArduPilot's response to actions such as `HAREKET` and `YAKLAS` while on the ground: the executor sends them, the expected state says "no change"; there is no separate scenario.
  - Multi-step plans where another move comes right after BEKLE: tried only with `DEVAM`.
  - The 4000-item estimate: the item mix was taken from these scenarios, not from A1's pilot test set; contention with 100 parallel SITLs was not measured.
  - Pyright in the editor cannot see `pymavlink` ("Import could not be resolved"). The code runs with `.venv/bin/python`. This is an environment configuration issue: a `pyrightconfig.json` (`venv: .venv`) is needed at the project root, and that path was not assigned to me.
