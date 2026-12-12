#!/bin/bash
# Tur 3, İş 1: 6 katmanlı ek-odaklı ön eğitim (BPE + Ek2) + BERTurk öğretmen ince ayarı & logit dışa aktarımı.
#SBATCH --job-name=trdronek-tur3-is1
#SBATCH --partition=kolyoz-cuda
#SBATCH --exclude=kolyoz31
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --gres=gpu:1
#SBATCH --mem-per-cpu=8000
#SBATCH --time=01:30:00
#SBATCH --output=/arf/scratch/stakan/mlm/calisma/tur3/slurm-is1-%j.out
#SBATCH --error=/arf/scratch/stakan/mlm/calisma/tur3/slurm-is1-%j.out

set -euo pipefail

ROOT=/arf/scratch/stakan/mlm
mkdir -p "${ROOT}/calisma/tur3"
export PYTHONUNBUFFERED=1 OMP_NUM_THREADS=8 TOKENIZERS_PARALLELISM=false
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_DATASETS_OFFLINE=1
export PYTHONPATH="${ROOT}/src"
export TMPDIR="${ROOT}/tmp/${SLURM_JOB_ID:-local}"
mkdir -p "$TMPDIR"
trap 'rm -rf "$TMPDIR"' EXIT

cd "$ROOT"
date
.venv/bin/python -c "import torch; assert torch.cuda.is_available(); print('GPU:', torch.cuda.get_device_name(0))"

# Çevrimdışı BERTurk snapshot'ı bul
snap() { ls -d "$1"/snapshots/*/ | head -1 | sed 's:/$::'; }
OGRETMEN_MODEL=$(snap /arf/home/stakan/.cache/huggingface/hub/models--dbmdz--bert-base-turkish-cased)
echo "Öğretmen model: $OGRETMEN_MODEL"

# 1) BPE ve Ek2 6-katmanlı ek-odaklı ön eğitim + 2) BERTurk öğretmen eğitimi (aynı H200'de paralel)
.venv/bin/python egitim/onegitim_v3.py --tur bpe --adim 150000 --dakika 50 \
    --ek-metin veri/egitim3/egitim.jsonl --alan-orani 0.15 \
    --cikti calisma/tur3/onegitim_bpe > calisma/tur3/onegitim_bpe.log 2>&1 &

.venv/bin/python egitim/onegitim_v3.py --tur ek2 --adim 150000 --dakika 50 \
    --ek-metin veri/egitim3/egitim.jsonl --alan-orani 0.15 \
    --cikti calisma/tur3/onegitim_ek2 > calisma/tur3/onegitim_ek2.log 2>&1 &

/arf/home/stakan/miniconda3/envs/seal/bin/python egitim/ogretmen.py --model "$OGRETMEN_MODEL" \
    --egitim veri/egitim3/egitim.jsonl --gelistirme veri/egitim3/gelistirme.jsonl \
    --donem 4 --yigin 64 --lr 4e-5 --cikti calisma/tur3/ogretmen \
    > calisma/tur3/ogretmen.log 2>&1 &

wait
date
tail -n 3 calisma/tur3/onegitim_bpe.log
tail -n 3 calisma/tur3/onegitim_ek2.log
tail -n 12 calisma/tur3/ogretmen.log
