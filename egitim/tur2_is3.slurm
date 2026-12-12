#!/bin/bash
# Tur 2, iş 3: yer özelliksiz ablasyonun yeniden koşusu (iş 2'de çözücüye yer sözlüğü verilmediği için çöktü).
#SBATCH -J a5b-is3
#SBATCH -p kolyoz-cuda
#SBATCH -N 1
#SBATCH -n 1
#SBATCH -c 16
#SBATCH --gres=gpu:1
#SBATCH --mem-per-cpu=8000
#SBATCH --time=01:00:00
#SBATCH -o calisma/tur2/slurm-is3-%j.out
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$PWD}"
export PYTHONPATH=src
date
.venv/bin/python egitim/ince_ayar2.py --tur ek2 --onegitim calisma/tur2/onegitim_ek2/mlm.pt \
  --egitim veri/egitim2/egitim.jsonl --gelistirme veri/egitim2/gelistirme.jsonl \
  --lr 0.002 --donem 8 --tohum 0 --yer 0 --cikti calisma/tur2/ek2_yersiz > calisma/tur2/ek2_yersiz.log 2>&1
date
tail -n 1 calisma/tur2/ek2_yersiz.log
