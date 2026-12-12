> English translation of [gorev-model.md](gorev-model.md). The Turkish original is authoritative.

Your task: write the MODEL AND DEPLOYMENT section of the design document into docs/parcalar/02-model.md. It must include:
1. Parameter accounting for the 1 MB int8 budget: embedding table, number of layers, hidden size, feed-forward size, heads — at least 3 concrete configurations; verify the parameter count and byte size of each with a Python calculation and put them in a table.
2. Tokenization options: BPE/WordPiece, suffix-based (morphological analyzer or unsupervised segmentation; verify the existence and license of tools such as Zemberek, TRMorph, Morfessor on the web), character or byte; for each, vocabulary size, embedding cost and effect on sequence length. How the budget will be equalized for a fair comparison.
3. Masked pre-training: Turkish corpus candidates (verify existence and license), mixing with in-domain synthetic command text, masking strategy (including suffix-level masking), distillation option.
4. Fine-tuning heads: action classification, argument extraction, confidence estimation for rejection.
5. Quantization: post-training and quantization-aware training, int8 and 4-bit options.
6. MCU deployment: flash, RAM and latency estimates for STM32H7 and ESP32-S3 (state that they are estimates; open the measurements on the Opt.Gear-1M and esp32-command-llm pages and use them as reference points), runtime options (TFLite Micro, CMSIS-NN, hand-written C).
7. Compute resource estimate for training (assume a single H100 GPU).
Finish with a single recommended configuration.
