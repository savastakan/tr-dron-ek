> English translation of [10-ortak-baglam-kod.md](10-ortak-baglam-kod.md). The Turkish original is authoritative.

# Shared context: A0–A2 code phase

First read `docs/tasarim.md`; if it conflicts with the section files, it takes precedence. Important changes:
- The flight software is **ArduPilot Copter**, not PX4; the simulation is ArduPilot SITL. No hardware, simulation only.
- The action set, names and item schema are as in `docs/parcalar/01-veri.md` (15 actions + `REDDET`, plans of at most 3 steps).

## Rules
- You are working as a worker; do not start other workers or panes, and do not use `ask_user_question`.
- Write only to the paths assigned to you in your task file. Do not modify other workers' files; you may read them, and forbidden paths are listed in your task.
- Python: `.venv/bin/python` (3.12; pytest and pymavlink installed). If you need extra packages, install them only into this environment with `.venv/bin/pip install` and mention it in your report. Do not install system-wide or into another environment.
- Do not submit Slurm jobs and do not use a GPU. You are on the login node: do not start long-running or many-core jobs (at most 4 processes). Shut down any background processes you started when you are done.
- There is no Git repository; do not run `git init`.
- Names and comments in code may be Turkish; write short and plain code, do not build unnecessary abstractions.
- Before saying you are done, run your tests and look at their output. Do not report something you have not tried, or that does not work, as working.
- Write your report to the `docs/raporlar/` file specified in your task: what was done, how to run it, measured numbers, what failed, what was not verified.
- When finished, write only the following in your final message: the report path, a summary of at most 6 bullet points, open questions.
