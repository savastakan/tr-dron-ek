> English translation of [gorev-olcum.md](gorev-olcum.md). The Turkish original is authoritative.

Your task: write the EVALUATION AND LITERATURE section of the design document into the file docs/parcalar/03-olcum.md. There are two parts.

PART A, evaluation plan:
1. Metrics: pair accuracy (both members correct), exact action match, argument F1, dangerous error rate (execution of a wrong action), coverage-risk curve for rejection; the definition of each.
2. Baselines: rule-based (regular expressions plus a morphological analyzer), the same architecture without pre-training, BPE vs. suffix-based tokenization, a large-LLM upper bound, a small multilingual model.
3. Ablations.
4. Execution-based scoring: a setup with PX4 SITL (Gazebo or jMAVSim) and MAVSDK; verify against the official documentation; which state variables are used to measure correctness.
5. Statistics: number of seeds, confidence intervals, paired tests, multiple comparisons.
6. MCU measurements: latency, peak RAM, energy.
7. Threats to validity and success criteria (including the thresholds at which the project counts as failed).

PART B, supplementary literature search. The orchestrator's search hit the quota on these three topics; complete it:
a. Linking case suffixes and spatial relations to robot or drone instructions in morphologically rich languages.
b. Misunderstanding of negation in robot or UAV natural-language commands, and safety benchmarks.
c. Turkish BERT below or around one million parameters, and morphology-based tokenization studies.
For each topic, list the studies you found with their link, a one-sentence finding and the impact on the project; write which query you ran on which source. At the end, say clearly whether the novelty claim holds or not; if a study you found refutes the claim, write this at the very beginning.
