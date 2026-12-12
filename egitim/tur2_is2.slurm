#!/bin/bash
# Tur 2, iş 2: ek tabanlı v2 taraması (yalnız geliştirme), sonra ana koşular:
#   bpe ve ek2, her biri 3 ince ayar tohumu (taramada seçilen lr/dönem);
#   ablasyon (ek2, tohum 0): yer özelliği yok; ret örnekleri yok.
#SBATCH -J a5b-is2
#SBATCH -p kolyoz-cuda
#SBATCH -N 1
#SBATCH -n 1
#SBATCH -c 16
#SBATCH --gres=gpu:1
#SBATCH --mem-per-cpu=8000
#SBATCH --time=02:30:00
#SBATCH -o calisma/tur2/slurm-is2-%j.out

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$PWD}"
export PYTHONPATH=src
E=veri/egitim2/egitim.jsonl
G=veri/egitim2/gelistirme.jsonl
ON_BPE=calisma/onegitim_bpe/mlm.pt
ON_EK2=calisma/tur2/onegitim_ek2/mlm.pt
date
for lr in 5e-4 1e-3 2e-3; do
  for d in 8 16; do
    .venv/bin/python egitim/ince_ayar2.py --tur ek2 --onegitim $ON_EK2 --egitim $E --gelistirme $G \
      --lr $lr --donem $d --sadece-dev --cikti calisma/tur2/tarama/ek2_lr${lr}_d${d} \
      > calisma/tur2/tarama/ek2_lr${lr}_d${d}.log 2>&1 &
  done
done
wait
date
read LR_BPE D_BPE < <(.venv/bin/python egitim/tarama_sec.py calisma/tur2/tarama bpe)
read LR_EK D_EK < <(.venv/bin/python egitim/tarama_sec.py calisma/tur2/tarama ek2)
echo "seçilen bpe: lr=$LR_BPE dönem=$D_BPE ; ek2: lr=$LR_EK dönem=$D_EK"
for t in 0 1 2; do
  .venv/bin/python egitim/ince_ayar2.py --tur bpe --onegitim $ON_BPE --egitim $E --gelistirme $G \
    --lr $LR_BPE --donem $D_BPE --tohum $t --cikti calisma/tur2/bpe_t$t > calisma/tur2/bpe_t$t.log 2>&1 &
  .venv/bin/python egitim/ince_ayar2.py --tur ek2 --onegitim $ON_EK2 --egitim $E --gelistirme $G \
    --lr $LR_EK --donem $D_EK --tohum $t --cikti calisma/tur2/ek2_t$t > calisma/tur2/ek2_t$t.log 2>&1 &
done
.venv/bin/python egitim/ince_ayar2.py --tur ek2 --onegitim $ON_EK2 --egitim $E --gelistirme $G \
  --lr $LR_EK --donem $D_EK --tohum 0 --yer 0 --cikti calisma/tur2/ek2_yersiz > calisma/tur2/ek2_yersiz.log 2>&1 &
.venv/bin/python egitim/ince_ayar2.py --tur ek2 --onegitim $ON_EK2 --egitim $E --gelistirme $G \
  --lr $LR_EK --donem $D_EK --tohum 0 --ret-yok --cikti calisma/tur2/ek2_retsiz > calisma/tur2/ek2_retsiz.log 2>&1 &
wait
date
for k in bpe_t0 bpe_t1 bpe_t2 ek2_t0 ek2_t1 ek2_t2 ek2_yersiz ek2_retsiz; do tail -n 1 calisma/tur2/$k.log; done
