> English translation of [gorev2-model.md](gorev2-model.md). The Turkish original is authoritative.

# Task A0: trying out the actions in ArduPilot SITL

Paths you may write to: `sitl/`, `docs/raporlar/A0-sitl.md`.

1. Install ArduPilot Copter SITL. First try the prebuilt binary: https://firmware.ardupilot.org/Copter/stable/SITL_x86_64_linux_gnu/arducopter (its existence has been verified). Download the default parameter file from the ArduPilot repository as a single file. If it does not work, try building from source; if that also fails, report the reason and stop.
2. Write `sitl/yurutucu.py`: it takes the JSON plan in `docs/parcalar/01-veri.md` §1.1 and sends it to SITL with pymavlink. One function per action.
3. Execute each of the 15 actions in SITL one at a time and measure the outcome with telemetry (position, altitude, heading, on ground/airborne, mode). For each action: the MAVLink command or message sent, ArduPilot's response (COMMAND_ACK), the measured final state, whether it worked.
4. For actions that do not work or behave differently in ArduPilot, find a working equivalent (e.g. `SET_POSITION_TARGET_LOCAL_NED`, GUIDED mode) and try it. Give the changes you propose to the action table in a separate table in the report; do not modify the `01-veri.md` file.
5. Write `sitl/puanla_durum.py`: state predicates that compare the gold plan with the post-execution telemetry (the table in `docs/parcalar/03-olcum.md` §A.4, with the Section 1 names). The gold plans themselves must pass these predicates; try each action at least 3 times and write down the pass rate.
6. Measure how long a command takes in simulation relative to real time and how far it drops with acceleration (`--speedup`); estimate the total time for 4000 test items.

The camera actions (`FOTO`, `VIDEO_*`) may not be testable in SITL without a camera; in that case write down whether the command was accepted and propose how it could be scored.
