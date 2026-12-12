> English translation of [00-ortak-baglam.md](00-ortak-baglam.md). The Turkish original is authoritative.

# Shared context (for the three workers)

## Project
A Turkish masked language model (encoder) that runs offline on the microcontroller aboard a drone (STM32H7 or ESP32-S3 class) and occupies about 1 MB on disk (int8, about 1M parameters). The model translates a written Turkish command into a closed set of actions and their arguments; the actions are mapped to MAVLink commands. Speech recognition is out of scope; the input is text.

## Claimed contribution (all three together)
1. Dataset: pairs of Turkish drone commands that differ by a single suffix (negation: "in" / "inme" [land / don't land]; case: "binaya git" / "binadan uzaklaş" [go to the building / move away from the building]; mood: "inebilirsin" / "inmelisin" [you may land / you must land]), with gold-label actions.
2. Model: an approximately 1 MB masked-pretrained encoder; suffix-based tokenization and BPE are compared under the same budget.
3. Measurement: the rate of getting both members of a pair right, and the "I'm not sure, please repeat" rejection; scored by executing in PX4 SITL.

## Known neighbouring work (scanned by the orchestrator, 9 December 2026)
- Drone control with Turkish commands, using large LLMs: Talk2Fly (Bilkent, https://ee.bilkent.edu.tr/fuar/2025/group_a5/a5_booklet.pdf), Atmaca (https://github.com/furkanisikay/llm-uav), RTEÜ AirSim architecture (https://avesis.erdogan.edu.tr/publication/details/bb291c03-2769-4bcd-9371-92214066d16e/oai).
- Small command models on MCUs, not Turkish, not drones: Opt.Gear-1M (https://huggingface.co/OptGear/Opt.Gear-1M; ~1M parameters, causal, English, STM32H747, W4 quantization), esp32-command-llm (https://github.com/BareiroJorge/esp32-llm-commands; 580K parameters), tinycue (https://github.com/avionicharshit-byte/tinycue).
- Drone commands with small English models: QuickCommand (https://doi.org/10.1109/issrew67781.2025.00086), TinyLink (https://github.com/grep265/tinylink), FunctionGemma-270M routers (https://huggingface.co/datasets/llama-farm/drone-router-dataset-navlink-v2), MAVLingo (https://doi.org/10.1109/ceii65291.2024.00025).
- Turkish robot command benchmark: TR-Robot-Komut (https://huggingface.co/datasets/mvdelibas/tr-robot-komut; tabletop robot arm, 750 paired groups, pairs are about ambiguity, synthetic templates, only large API models measured).
- Turkish minimal pairs: TurBLiMP (https://aclanthology.org/2025.emnlp-main.834/), BLiMPPI (https://doi.org/10.48550/arxiv.2610.13607).

## Rules for everyone
- You are working as a worker; do not start other workers or panes, and do not use `ask_user_question`.
- Write only to the single file assigned to you. Do not write code, start training, submit Slurm jobs, or install packages.
- Write in Turkish. Length between 150 and 300 lines of Markdown.
- Compute numbers or show their source; if something is an estimate, mark it as "estimate". Do not cite a source as if you had read it when you have not opened and read it; do not fabricate sources. Collect everything you could not verify at the end of the document under a "Not verified" heading.
- If web search hits its quota, use the OpenAlex, arXiv and Semantic Scholar APIs with `curl` (internet works directly on the login node).
- If Python is needed, use `~/miniconda3/envs/seal/bin/python`.
- Where a decision is required, make a single recommendation, give its rationale in one or two sentences, and keep the options short.
- When finished, write only the following in your final message: the file path, a summary of at most 6 bullet points, and open questions.
