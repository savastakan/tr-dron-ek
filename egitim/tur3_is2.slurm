#!/bin/bash
# Tur 3, İş 2: 1 MB GorevV3 öğrenci modelleri (BPE 3 tohum + Ek2 3 tohum + 3 ablasyon) + gerçek int8 + Melez-v2.
#SBATCH --job-name=trdronek-tur3-is2
#SBATCH --partition=kolyoz-cuda
#SBATCH --exclude=kolyoz31
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --gres=gpu:1
#SBATCH --mem-per-cpu=8000
#SBATCH --time=02:00:00
#SBATCH --output=/arf/scratch/stakan/mlm/calisma/tur3/slurm-is2-%j.out
#SBATCH --error=/arf/scratch/stakan/mlm/calisma/tur3/slurm-is2-%j.out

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

E=veri/egitim3/egitim.jsonl
G=veri/egitim3/gelistirme.jsonl
OG=calisma/tur3/ogretmen/ogretmen_logit.pt
ON_BPE=calisma/tur3/onegitim_bpe/mlm.pt
ON_EK2=calisma/tur3/onegitim_ek2/mlm.pt

# Dalga 1: BPE (3 tohum) + Ek2 (tohum 0, 1)
for t in 0 1 2; do
  .venv/bin/python egitim/ince_ayar_v3.py --tur bpe --onegitim "$ON_BPE" --ogretmen-logit "$OG" \
      --egitim "$E" --gelistirme "$G" --ozellik-modu tam --donem 14 --lr 1.5e-3 --tohum "$t" \
      --cikti "calisma/tur3/v3_bpe_t$t" > "calisma/tur3/v3_bpe_t$t.log" 2>&1 &
done
for t in 0 1; do
  .venv/bin/python egitim/ince_ayar_v3.py --tur ek2 --onegitim "$ON_EK2" --ogretmen-logit "$OG" \
      --egitim "$E" --gelistirme "$G" --ozellik-modu tam --donem 14 --lr 1.5e-3 --tohum "$t" \
      --cikti "calisma/tur3/v3_ek2_t$t" > "calisma/tur3/v3_ek2_t$t.log" 2>&1 &
done
wait
echo "Dalga 1 bitti:"; date

# Dalga 2: Ek2 (tohum 2) + 3 ablasyon (damıtmasız, yalnız yer ipucu, çift/güvenlik cezasız)
.venv/bin/python egitim/ince_ayar_v3.py --tur ek2 --onegitim "$ON_EK2" --ogretmen-logit "$OG" \
    --egitim "$E" --gelistirme "$G" --ozellik-modu tam --donem 14 --lr 1.5e-3 --tohum 2 \
    --cikti calisma/tur3/v3_ek2_t2 > calisma/tur3/v3_ek2_t2.log 2>&1 &

.venv/bin/python egitim/ince_ayar_v3.py --tur bpe --onegitim "$ON_BPE" \
    --egitim "$E" --gelistirme "$G" --ozellik-modu tam --donem 14 --lr 1.5e-3 --kd-agirlik 0.0 --tohum 0 \
    --cikti calisma/tur3/v3_bpe_damitmasiz > calisma/tur3/v3_bpe_damitmasiz.log 2>&1 &

.venv/bin/python egitim/ince_ayar_v3.py --tur bpe --onegitim "$ON_BPE" --ogretmen-logit "$OG" \
    --egitim "$E" --gelistirme "$G" --ozellik-modu yer --donem 14 --lr 1.5e-3 --tohum 0 \
    --cikti calisma/tur3/v3_bpe_yalniz_yer > calisma/tur3/v3_bpe_yalniz_yer.log 2>&1 &

.venv/bin/python egitim/ince_ayar_v3.py --tur bpe --onegitim "$ON_BPE" --ogretmen-logit "$OG" \
    --egitim "$E" --gelistirme "$G" --ozellik-modu tam --donem 14 --lr 1.5e-3 \
    --cift-agirlik 0.0 --guvenlik-agirlik 1.0 --tohum 0 \
    --cikti calisma/tur3/v3_bpe_ciftsiz > calisma/tur3/v3_bpe_ciftsiz.log 2>&1 &
wait
echo "Dalga 2 bitti:"; date

# Melez-v2 (görülmüş kümelerde güvenlik-kilitli eşik seçimi ve özet)
.venv/bin/python egitim/melez_v2.py --model-koku calisma/tur3 --on-ek v3_bpe --cikti calisma/tur3/melez_v2_bpe
.venv/bin/python egitim/melez_v2.py --model-koku calisma/tur3 --on-ek v3_bpe --sonek _int8 --cikti calisma/tur3/melez_v2_bpe_int8
.venv/bin/python egitim/melez_v2.py --model-koku calisma/tur3 --on-ek v3_ek2 --cikti calisma/tur3/melez_v2_ek2

for k in v3_bpe_t0 v3_bpe_t1 v3_bpe_t2 v3_ek2_t0 v3_ek2_t1 v3_ek2_t2 v3_bpe_damitmasiz v3_bpe_yalniz_yer v3_bpe_ciftsiz; do
  echo "=== $k ==="
  tail -n 9 "calisma/tur3/$k.log"
done
date
