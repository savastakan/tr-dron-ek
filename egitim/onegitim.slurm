#!/bin/bash
# A4b ön eğitim: BPE ve ek tabanlı MLM aynı GPU'da paralel, koşu başına 45 dk.
# Gönder: ssh -o BatchMode=yes cuda-ui 'cd /path/to/tr-dron-ek && sbatch egitim/onegitim.slurm'
#SBATCH -J a4b-onegitim
#SBATCH -p kolyoz-cuda
#SBATCH -N 1
#SBATCH -n 1
#SBATCH -c 16
#SBATCH --gres=gpu:1
#SBATCH --mem-per-cpu=8000
#SBATCH --time=01:30:00
#SBATCH -o calisma/slurm-onegitim-%j.out

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$PWD}"
export PYTHONPATH=src
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
.venv/bin/python -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
date
for t in bpe ek; do
  .venv/bin/python egitim/onegitim.py --tur "$t" --dakika 45 --cikti "calisma/onegitim_$t" \
    > "calisma/onegitim_$t.log" 2>&1 &
done
wait
date
tail -n 3 calisma/onegitim_bpe.log calisma/onegitim_ek.log
