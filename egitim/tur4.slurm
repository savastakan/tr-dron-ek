#!/bin/bash
# Tur 4 (tek birleşik H200 işi):
#   1) BERTurk-v4 öğretmen (Veri-v4 76K bileşimsel) + logit dışa aktarımı (~8 dk)
#   2) Dalga 1: 1 MB GorevV4 (BPE 3 tohum + Ek2 t0) (~28 dk)
#   3) Dalga 2: 1 MB GorevV4 (Ek2 t1, t2 + karakter-ek ablasyonu + damıtmasız ablasyon) (~28 dk)
#   4) Güvenlik Kilitli Melez-v3 eşik seçimi (~1 dk)
#SBATCH --job-name=trdronek-tur4
#SBATCH --partition=kolyoz-cuda
#SBATCH --exclude=kolyoz31
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --gres=gpu:1
#SBATCH --mem-per-cpu=8000
#SBATCH --time=02:30:00
#SBATCH --output=/arf/scratch/stakan/mlm/calisma/tur4/slurm-tur4-%j.out
#SBATCH --error=/arf/scratch/stakan/mlm/calisma/tur4/slurm-tur4-%j.out

set -euo pipefail

ROOT=/arf/scratch/stakan/mlm
mkdir -p "${ROOT}/calisma/tur4"
export PYTHONUNBUFFERED=1 OMP_NUM_THREADS=8 TOKENIZERS_PARALLELISM=false
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_DATASETS_OFFLINE=1
export PYTHONPATH="${ROOT}/src:${ROOT}/egitim"
export TMPDIR="${ROOT}/tmp/${SLURM_JOB_ID:-local}"
mkdir -p "$TMPDIR"
trap 'rm -rf "$TMPDIR"' EXIT

cd "$ROOT"
date
.venv/bin/python -c "import torch; assert torch.cuda.is_available(); print('GPU:', torch.cuda.get_device_name(0))"

snap() { ls -d "$1"/snapshots/*/ | head -1 | sed 's:/$::'; }
OGRETMEN_MODEL=$(snap /arf/home/stakan/.cache/huggingface/hub/models--dbmdz--bert-base-turkish-cased)

E=veri/egitim4/egitim.jsonl
G=veri/egitim4/gelistirme.jsonl
OG=calisma/tur4/ogretmen/ogretmen_logit.pt
ON_BPE=calisma/tur3/onegitim_bpe/mlm.pt
ON_EK2=calisma/tur3/onegitim_ek2/mlm.pt

echo "=== Faz 1: BERTurk-v4 Öğretmen ==="; date
/arf/home/stakan/miniconda3/envs/seal/bin/python egitim/ogretmen.py \
    --model "$OGRETMEN_MODEL" --egitim "$E" --gelistirme "$G" \
    --donem 4 --yigin 64 --lr 4e-5 --cikti calisma/tur4/ogretmen \
    --tahmin-ek onay2:veri/onay2/onay2.jsonl:veri/onay2/yerler.txt \
    > calisma/tur4/ogretmen.log 2>&1
tail -n 12 calisma/tur4/ogretmen.log

echo "=== Faz 2: Dalga 1 (v4_bpe t0..2 + v4_ek2 t0) ==="; date
PIDS=()
for t in 0 1 2; do
  .venv/bin/python egitim/ince_ayar_v4.py --tur bpe --onegitim "$ON_BPE" --ogretmen-logit "$OG" \
      --egitim "$E" --gelistirme "$G" --ozellik-modu tam --karakter-ek 1 --donem 14 --lr 1.5e-3 --tohum "$t" \
      --cikti "calisma/tur4/v4_bpe_t$t" > "calisma/tur4/v4_bpe_t$t.log" 2>&1 &
  PIDS+=($!)
done
.venv/bin/python egitim/ince_ayar_v4.py --tur ek2 --onegitim "$ON_EK2" --ogretmen-logit "$OG" \
    --egitim "$E" --gelistirme "$G" --ozellik-modu tam --karakter-ek 1 --donem 14 --lr 1.5e-3 --tohum 0 \
    --cikti calisma/tur4/v4_ek2_t0 > calisma/tur4/v4_ek2_t0.log 2>&1 &
PIDS+=($!)
for p in "${PIDS[@]}"; do wait "$p"; done
echo "Dalga 1 bitti:"; date

echo "=== Faz 3: Dalga 2 (v4_ek2 t1..2 + 2 ablasyon) ==="; date
PIDS=()
for t in 1 2; do
  .venv/bin/python egitim/ince_ayar_v4.py --tur ek2 --onegitim "$ON_EK2" --ogretmen-logit "$OG" \
      --egitim "$E" --gelistirme "$G" --ozellik-modu tam --karakter-ek 1 --donem 14 --lr 1.5e-3 --tohum "$t" \
      --cikti "calisma/tur4/v4_ek2_t$t" > "calisma/tur4/v4_ek2_t$t.log" 2>&1 &
  PIDS+=($!)
done
.venv/bin/python egitim/ince_ayar_v4.py --tur ek2 --onegitim "$ON_EK2" --ogretmen-logit "$OG" \
    --egitim "$E" --gelistirme "$G" --ozellik-modu tam --karakter-ek 0 --donem 14 --lr 1.5e-3 --tohum 0 \
    --cikti calisma/tur4/v4_ek2_karaktersiz > calisma/tur4/v4_ek2_karaktersiz.log 2>&1 &
PIDS+=($!)
.venv/bin/python egitim/ince_ayar_v4.py --tur ek2 --onegitim "$ON_EK2" \
    --egitim "$E" --gelistirme "$G" --ozellik-modu tam --karakter-ek 1 --kd-agirlik 0.0 --donem 14 --lr 1.5e-3 --tohum 0 \
    --cikti calisma/tur4/v4_ek2_damitmasiz > calisma/tur4/v4_ek2_damitmasiz.log 2>&1 &
PIDS+=($!)
for p in "${PIDS[@]}"; do wait "$p"; done
echo "Dalga 2 bitti:"; date

echo "=== Faz 4: Melez-v3 ==="; date
.venv/bin/python egitim/melez_v3.py --model-koku calisma/tur4 --on-ek v4_ek2 --sonek _int8 --cikti calisma/tur4/melez_v3_ek2_int8
.venv/bin/python egitim/melez_v3.py --model-koku calisma/tur4 --on-ek v4_bpe --sonek _int8 --cikti calisma/tur4/melez_v3_bpe_int8

for k in v4_bpe_t0 v4_bpe_t1 v4_bpe_t2 v4_ek2_t0 v4_ek2_t1 v4_ek2_t2 v4_ek2_karaktersiz v4_ek2_damitmasiz; do
  echo "=== $k ==="
  tail -n 10 "calisma/tur4/$k.log"
done
date
