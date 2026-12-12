#!/bin/bash
# A4b ince ayar: üç koşul aynı GPU'da paralel (BPE+ön eğitim, ek+ön eğitim, BPE ön eğitimsiz).
# Gönder: ssh -o BatchMode=yes cuda-ui 'cd /path/to/tr-dron-ek && sbatch egitim/ince_ayar.slurm'
#SBATCH -J a4b-ince
#SBATCH -p kolyoz-cuda
#SBATCH -N 1
#SBATCH -n 1
#SBATCH -c 16
#SBATCH --gres=gpu:1
#SBATCH --mem-per-cpu=8000
#SBATCH --time=01:00:00
#SBATCH -o calisma/slurm-ince-%j.out

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$PWD}"
export PYTHONPATH=src
date
.venv/bin/python egitim/ince_ayar.py --tur bpe --onegitim calisma/onegitim_bpe/mlm.pt --cikti calisma/bpe_on \
  > calisma/bpe_on.log 2>&1 &
.venv/bin/python egitim/ince_ayar.py --tur ek --onegitim calisma/onegitim_ek/mlm.pt --cikti calisma/ek_on \
  > calisma/ek_on.log 2>&1 &
.venv/bin/python egitim/ince_ayar.py --tur bpe --cikti calisma/bpe_sifir > calisma/bpe_sifir.log 2>&1 &
wait
date
tail -n 2 calisma/bpe_on.log calisma/ek_on.log calisma/bpe_sifir.log
