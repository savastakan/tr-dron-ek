#!/bin/bash
# Tur 2, iş 1: ek tabanlı v2 ön eğitimi (45 dk) + BPE ince ayar taraması (yalnız geliştirme), aynı GPU'da.
#SBATCH -J a5b-is1
#SBATCH -p kolyoz-cuda
#SBATCH -N 1
#SBATCH -n 1
#SBATCH -c 16
#SBATCH --gres=gpu:1
#SBATCH --mem-per-cpu=8000
#SBATCH --time=01:30:00
#SBATCH -o calisma/tur2/slurm-is1-%j.out

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$PWD}"
export PYTHONPATH=src
E=veri/egitim2/egitim.jsonl
G=veri/egitim2/gelistirme.jsonl
mkdir -p calisma/tur2/tarama
date
.venv/bin/python egitim/onegitim.py --tur ek2 --dakika 45 --adim 80000 --cikti calisma/tur2/onegitim_ek2 \
  > calisma/tur2/onegitim_ek2.log 2>&1 &
for lr in 5e-4 1e-3 2e-3; do
  for d in 8 16; do
    .venv/bin/python egitim/ince_ayar2.py --tur bpe --onegitim calisma/onegitim_bpe/mlm.pt --egitim $E --gelistirme $G \
      --lr $lr --donem $d --sadece-dev --cikti calisma/tur2/tarama/bpe_lr${lr}_d${d} \
      > calisma/tur2/tarama/bpe_lr${lr}_d${d}.log 2>&1 &
  done
done
wait
date
.venv/bin/python egitim/tarama_sec.py calisma/tur2/tarama bpe
tail -n 2 calisma/tur2/onegitim_ek2.log
