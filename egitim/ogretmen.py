"""Tur 3 öğretmen modeli (BERTurk / HF kodlayıcı): ince ayar, tavan ölçümü ve damıtma logitleri.

110M parametreli Türkçe BERT (`dbmdz/bert-base-turkish-cased` yerel snapshot'ı) üzerine
`GorevV3` ile birebir aynı görev başlarını (3 adımlı dikkat havuzlaması + argüman başları
+ sözcük etiketi) takar, `veri/egitim3/egitim.jsonl` üzerinde eğitir ve:
  1. Görülmüş test kümeleri için tahmin dosyaları (tavan ölçümü),
  2. `ogretmen_logit.pt`: eğitim kümesindeki her öğenin tüm başlıklarındaki fp16 öğretmen
     logitleri (1 MB öğrenci modele bilgi damıtma için) üretir.

Kullanım:
  PYTHONPATH=src .venv/bin/python egitim/ogretmen.py \
      --model /yol/bert-base-turkish-cased \
      --egitim veri/egitim3/egitim.jsonl --gelistirme veri/egitim3/gelistirme.jsonl \
      --cikti calisma/tur3/ogretmen
"""

from __future__ import annotations

import argparse
import json
import math
import random
import time
from pathlib import Path

import torch
import torch.nn.functional as F
from torch import nn
from transformers import AutoModel, AutoTokenizer

from trdronek import puanla
from trdronek.model.ag import ADIM1, ADIM23, DONUS, GORELI, SOZCUK_ETIKET, YON, cos_lr
from trdronek.model.veri import coz, hedefler, jsonl, yerler_oku
from trdronek.model.veri_v3 import sozcuk_ozellikleri

KOK = Path(__file__).resolve().parents[1]
PILOT_YER = KOK / "src/trdronek/taban/yerler_pilot.txt"
KUMELER = {
    "pilot_test": ("veri/pilot/test.jsonl", PILOT_YER),
    "kalip_ayrik": ("veri/zor/kalip_ayrik.jsonl", PILOT_YER),
    "gurultu": ("veri/zor/gurultu.jsonl", PILOT_YER),
    "bozuk_ek": ("veri/zor/bozuk_ek.jsonl", PILOT_YER),
    "uzun": ("veri/zor/uzun.jsonl", PILOT_YER),
    "yeni_sozcuk": ("veri/zor/yeni_sozcuk.jsonl", KOK / "veri/zor/yeni_sozcuk_yerler.txt"),
    "serbest": ("veri/zor/serbest.jsonl", KOK / "veri/zor/serbest_yerler.txt"),
    "onay": ("veri/onay/onay.jsonl", KOK / "veri/onay/yerler.txt"),
}

_YER_ONBELLEK: dict = {}


def oge_yerleri(o, varsayilan):
    y = o.get("yer_sozlugu")
    if y is None:
        return varsayilan
    if isinstance(y, list):
        return y
    if y not in _YER_ONBELLEK:
        _YER_ONBELLEK[y] = yerler_oku(KOK / y)
    return _YER_ONBELLEK[y]


def etiket_yolu(yol):
    p = Path(yol)
    return p.with_name(p.stem + "_etiket.jsonl")


class OgretmenGorev(nn.Module):
    def __init__(self, model_yolu: str, ozellik_sayisi: int = 8):
        super().__init__()
        self.enc = AutoModel.from_pretrained(model_yolu, local_files_only=True)
        d = self.enc.config.hidden_size
        self.d = d
        self.ozellik_proj = nn.Linear(ozellik_sayisi, d, bias=False) if ozellik_sayisi > 0 else None
        if self.ozellik_proj is not None:
            nn.init.zeros_(self.ozellik_proj.weight)
        self.adim_sorgu = nn.Parameter(torch.randn(3, d) * 0.02)
        self.drop = nn.Dropout(0.1)
        self.adim1 = nn.Linear(d, len(ADIM1))
        self.adim2 = nn.Linear(d, len(ADIM23))
        self.adim3 = nn.Linear(d, len(ADIM23))
        self.yon = nn.Linear(d, len(YON))
        self.goreli = nn.Linear(d, len(GORELI))
        self.donus = nn.Linear(d, len(DONUS))
        self.sozcuk = nn.Linear(d, len(SOZCUK_ETIKET))

    def forward(self, input_ids, attention_mask, widx, n_soz, oz=None):
        emb = self.enc.get_input_embeddings()(input_ids)
        if self.ozellik_proj is not None and oz is not None:
            emb = emb + self.ozellik_proj(oz.to(emb.dtype))
        # BERT embeddings: position + token_type + LayerNorm
        # En güvenli yol: inputs_embeds geçirerek BERT'in kendi position+LN katmanlarını kullanmak
        out = self.enc(inputs_embeds=emb, attention_mask=attention_mask)
        h = self.drop(out.last_hidden_state)  # (B, T, d)
        B, T, d = h.shape
        cls = h[:, 0]
        dolgu = attention_mask.bool()
        skor = torch.einsum("btd,kd->bkt", h, self.adim_sorgu) / math.sqrt(d)
        skor = skor.masked_fill(~dolgu[:, None, :], -1e4)
        agirlik = skor.softmax(dim=-1)
        havuz = torch.einsum("bkt,btd->bkd", agirlik, h)
        adim_h = cls[:, None, :] + havuz

        W = int(n_soz.max().item()) if n_soz.numel() else 1
        idx = widx.clamp(min=0)
        gecerli = (widx >= 0).float()
        top = torch.zeros(B, max(W, 1), d, device=h.device, dtype=h.dtype)
        top.scatter_add_(1, idx[..., None].expand(-1, -1, d), h * gecerli[..., None])
        say = torch.zeros(B, max(W, 1), device=h.device, dtype=h.dtype)
        say.scatter_add_(1, idx, gecerli)
        sozcuk_h = top / say.clamp(min=1)[..., None]

        return {
            "adim1": self.adim1(adim_h[:, 0]),
            "adim2": self.adim2(adim_h[:, 1]),
            "adim3": self.adim3(adim_h[:, 2]),
            "yon": self.yon(adim_h),
            "goreli": self.goreli(adim_h),
            "donus": self.donus(adim_h),
            "sozcuk": self.sozcuk(sozcuk_h),
        }


def hf_ornek(tok, sozcukler: list[str], kayit=None, yerler=None, oz_mod="tam") -> dict:
    enc = tok(sozcukler, is_split_into_words=True, truncation=True, max_length=128)
    ids = enc["input_ids"]
    wids = [-1 if w is None else int(w) for w in enc.word_ids()]
    soz_oz = sozcuk_ozellikleri(sozcukler, yerler, oz_mod)
    dim = len(soz_oz[0]) if soz_oz else 0
    oz = [soz_oz[w] if w >= 0 else [0.0] * dim for w in wids]
    o = {"ids": ids, "widx": wids, "n_soz": len(sozcukler), "oz": oz, "oz_dim": dim}
    if kayit is not None:
        o["hedef"] = hedefler(kayit)
    return o


def hf_yigin(ornekler: list[dict], pad_id: int, cihaz: str) -> dict:
    B = len(ornekler)
    T = max(len(o["ids"]) for o in ornekler)
    W = max(o["n_soz"] for o in ornekler)
    D_oz = ornekler[0]["oz_dim"]
    ids = torch.full((B, T), pad_id, dtype=torch.long)
    mask = torch.zeros((B, T), dtype=torch.long)
    widx = torch.full((B, T), -1, dtype=torch.long)
    oz = torch.zeros((B, T, D_oz), dtype=torch.float) if D_oz > 0 else None
    for i, o in enumerate(ornekler):
        L = len(o["ids"])
        ids[i, :L] = torch.tensor(o["ids"], dtype=torch.long)
        mask[i, :L] = 1
        widx[i, :L] = torch.tensor(o["widx"], dtype=torch.long)
        if oz is not None:
            oz[i, :L] = torch.tensor(o["oz"], dtype=torch.float)
    y = {
        "ids": ids.to(cihaz),
        "mask": mask.to(cihaz),
        "widx": widx.to(cihaz),
        "n_soz": torch.tensor([o["n_soz"] for o in ornekler], dtype=torch.long).to(cihaz),
        "oz": oz.to(cihaz) if oz is not None else None,
    }
    if "hedef" in ornekler[0]:
        h = [o["hedef"] for o in ornekler]
        for k in ("adim1", "adim2", "adim3", "yon", "goreli", "donus"):
            y[k] = torch.tensor([x[k] for x in h], dtype=torch.long).to(cihaz)
        soz = torch.full((B, W), -100, dtype=torch.long)
        for i, (o, x) in enumerate(zip(ornekler, h)):
            var = set(o["widx"]) - {-1}
            for j, e in enumerate(x["sozcuk"]):
                if j in var:
                    soz[i, j] = e
        y["sozcuk"] = soz.to(cihaz)
    return y


def kayip(c, y):
    # BEKLE ve REDDET için hafif güvenlik ağırlığı (1.5x)
    w1 = torch.ones(len(ADIM1), device=c["adim1"].device)
    w1[ADIM1.index("BEKLE")] = 1.5
    for idx_c, ad in enumerate(ADIM1):
        if ad.startswith("REDDET:"):
            w1[idx_c] = 1.5
    k = (F.cross_entropy(c["adim1"], y["adim1"], weight=w1)
         + F.cross_entropy(c["adim2"], y["adim2"])
         + F.cross_entropy(c["adim3"], y["adim3"]))
    for ad in ("yon", "goreli", "donus"):
        k = k + F.cross_entropy(c[ad].flatten(0, 1), y[ad].flatten())
    s = c["sozcuk"]
    return k + F.cross_entropy(s.flatten(0, 1), y["sozcuk"][:, : s.shape[1]].flatten(), ignore_index=-100)


@torch.no_grad()
def tahmin_al(model, tok, ogeler, yer_fn, cihaz, B=128):
    model.eval()
    pad_id = tok.pad_token_id if tok.pad_token_id is not None else 0
    cikti = []
    for i in range(0, len(ogeler), B):
        parti = ogeler[i:i + B]
        soz = [o["metin"].split(" ") for o in parti]
        y = hf_yigin([hf_ornek(tok, s, None, yer_fn(o)) for s, o in zip(soz, parti)], pad_id, cihaz)
        with torch.autocast(cihaz, dtype=torch.bfloat16, enabled=cihaz == "cuda"):
            c = model(y["ids"], y["mask"], y["widx"], y["n_soz"], y["oz"])
        c_cpu = {k: v.float().cpu() for k, v in c.items()}
        for j in range(len(parti)):
            plan, guven, tip = coz(c_cpu, j, soz[j], yer_fn(parti[j]), T=1.0)
            cikti.append({"id": parti[j]["id"], "tahmin": plan, "guven": round(guven, 6), "cozum": tip})
    model.train()
    return cikti


@torch.no_grad()
def logit_disari_aktar(model, tok, orn: list[dict], cihaz: str, cikti_yol: Path, B=256):
    """Tüm eğitim öğelerinin öğretmen logitlerini sıkı fp16 biçiminde kaydeder."""
    model.eval()
    pad_id = tok.pad_token_id if tok.pad_token_id is not None else 0
    N = len(orn)
    adim1 = torch.empty((N, len(ADIM1)), dtype=torch.float16)
    adim2 = torch.empty((N, len(ADIM23)), dtype=torch.float16)
    adim3 = torch.empty((N, len(ADIM23)), dtype=torch.float16)
    yon = torch.empty((N, 3, len(YON)), dtype=torch.float16)
    goreli = torch.empty((N, 3, len(GORELI)), dtype=torch.float16)
    donus = torch.empty((N, 3, len(DONUS)), dtype=torch.float16)
    # Sözcük logitlerini tek düzleştirilmiş dizi + ofsetlerle sakla (sıfır dolgu israfı)
    soz_parcalar = []
    soz_ofset = [0]
    for i in range(0, N, B):
        parti = orn[i:i + B]
        y = hf_yigin(parti, pad_id, cihaz)
        with torch.autocast(cihaz, dtype=torch.bfloat16, enabled=cihaz == "cuda"):
            c = model(y["ids"], y["mask"], y["widx"], y["n_soz"], y["oz"])
        j1 = i + len(parti)
        adim1[i:j1] = c["adim1"].half().cpu()
        adim2[i:j1] = c["adim2"].half().cpu()
        adim3[i:j1] = c["adim3"].half().cpu()
        yon[i:j1] = c["yon"].half().cpu()
        goreli[i:j1] = c["goreli"].half().cpu()
        donus[i:j1] = c["donus"].half().cpu()
        soz_cpu = c["sozcuk"].half().cpu()
        for k, o in enumerate(parti):
            ns = o["n_soz"]
            soz_parcalar.append(soz_cpu[k, :ns])
            soz_ofset.append(soz_ofset[-1] + ns)
    soz_duz = torch.cat(soz_parcalar, dim=0)
    torch.save({
        "adim1": adim1, "adim2": adim2, "adim3": adim3,
        "yon": yon, "goreli": goreli, "donus": donus,
        "sozcuk_duz": soz_duz, "sozcuk_ofset": torch.tensor(soz_ofset, dtype=torch.int64),
    }, cikti_yol)
    model.train()
    print(f"öğretmen logitleri yazıldı: {cikti_yol} ({cikti_yol.stat().st_size / 1e6:.1f} MB)", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, help="yerel HF model dizini (ör. bert-base-turkish-cased)")
    ap.add_argument("--egitim", default="veri/egitim3/egitim.jsonl")
    ap.add_argument("--gelistirme", default="veri/egitim3/gelistirme.jsonl")
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--donem", type=int, default=4)
    ap.add_argument("--yigin", type=int, default=64)
    ap.add_argument("--lr", type=float, default=4e-5)
    ap.add_argument("--tohum", type=int, default=0)
    ap.add_argument("--tahmin-ek", nargs="*", default=[], help="ek tahmin edilecek AD:ALTIN:YER üçlüleri")
    ap.add_argument("--sadece-tahmin", action="store_true")
    a = ap.parse_args()

    cikti = Path(a.cikti)
    cikti.mkdir(parents=True, exist_ok=True)
    cihaz = "cuda" if torch.cuda.is_available() else "cpu"
    random.seed(a.tohum)
    torch.manual_seed(a.tohum)

    tok = AutoTokenizer.from_pretrained(a.model, local_files_only=True)
    pad_id = tok.pad_token_id if tok.pad_token_id is not None else 0
    model = OgretmenGorev(a.model, ozellik_sayisi=8).to(cihaz)

    if a.sadece_tahmin:
        model.load_state_dict(torch.load(cikti / "en_iyi.pt", map_location=cihaz, weights_only=True))
    else:
        eg_altin = jsonl(KOK / a.egitim)
        eg_et = {k["id"]: k for k in jsonl(KOK / etiket_yolu(a.egitim))}
        dev_altin = jsonl(KOK / a.gelistirme)
        dev_et = {k["id"]: k for k in jsonl(KOK / etiket_yolu(a.gelistirme))}
        vars_yer = yerler_oku(PILOT_YER)

        print("öğretmen verisi hazırlanıyor...", flush=True)
        eg_orn = [hf_ornek(tok, eg_et[o["id"]]["sozcukler"], eg_et[o["id"]], oge_yerleri(o, vars_yer))
                  for o in eg_altin]
        dev_orn = [hf_ornek(tok, dev_et[o["id"]]["sozcukler"], dev_et[o["id"]], oge_yerleri(o, vars_yer))
                   for o in dev_altin]

        # Kodlayıcı ve başlar için ayrı lr
        bas_param = [p for n, p in model.named_parameters() if not n.startswith("enc.")]
        enc_param = [p for n, p in model.named_parameters() if n.startswith("enc.")]
        opt = torch.optim.AdamW([
            {"params": enc_param, "lr": a.lr, "weight_decay": 0.01},
            {"params": bas_param, "lr": a.lr * 10, "weight_decay": 0.01},
        ])

        adim_donem = (len(eg_orn) + a.yigin - 1) // a.yigin
        toplam = adim_donem * a.donem
        isinma = max(1, toplam // 10)
        en_iyi = (-1.0, None)
        gunluk = {"ayar": vars(a), "donemler": []}
        t0 = time.time()
        adim = 0

        for d in range(a.donem):
            ind = list(range(len(eg_orn)))
            random.shuffle(ind)
            top_k, say = 0.0, 0
            for i in range(0, len(ind), a.yigin):
                oran = cos_lr(adim, toplam, isinma, 1.0)
                opt.param_groups[0]["lr"] = a.lr * oran
                opt.param_groups[1]["lr"] = a.lr * 10 * oran
                y = hf_yigin([eg_orn[j] for j in ind[i:i + a.yigin]], pad_id, cihaz)
                with torch.autocast(cihaz, dtype=torch.bfloat16, enabled=cihaz == "cuda"):
                    c = model(y["ids"], y["mask"], y["widx"], y["n_soz"], y["oz"])
                    k = kayip(c, y)
                opt.zero_grad(set_to_none=True)
                k.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step()
                top_k += k.item()
                say += 1
                adim += 1
            tah = tahmin_al(model, tok, dev_altin, lambda o: oge_yerleri(o, vars_yer), cihaz)
            s, _ = puanla.puanla(dev_altin, tah, bootstrap=0)
            m = s["genel"]["metrik"]
            skor = m["cift_dogrulugu"] - 0.5 * m["yanlis_yurutme"]
            kay = {"donem": d + 1, "kayip": round(top_k / say, 4),
                   "dev_cd": round(m["cift_dogrulugu"], 4), "dev_yy": round(m["yanlis_yurutme"], 4),
                   "dev_tye": round(m["tam_yapi"], 4), "sure_s": round(time.time() - t0, 1)}
            gunluk["donemler"].append(kay)
            print("öğretmen", kay, flush=True)
            if skor > en_iyi[0]:
                en_iyi = (skor, d + 1)
                torch.save(model.state_dict(), cikti / "en_iyi.pt")

        model.load_state_dict(torch.load(cikti / "en_iyi.pt", map_location=cihaz, weights_only=True))
        gunluk["en_iyi_donem"] = en_iyi[1]
        (cikti / "gunluk.json").write_text(json.dumps(gunluk, indent=1, ensure_ascii=False), encoding="utf-8")

        # Eğitim logitlerini damıtma için kaydet
        logit_disari_aktar(model, tok, eg_orn, cihaz, cikti / "ogretmen_logit.pt")

        # Görülmüş kümelerde tavan tahminleri
        for ad, (yol, yer_yol) in KUMELER.items():
            ogeler = jsonl(KOK / yol)
            yerler = yerler_oku(yer_yol)
            tah = tahmin_al(model, tok, ogeler, lambda o, y=yerler: y, cihaz)
            (cikti / f"tahmin_{ad}.jsonl").write_text(
                "".join(json.dumps(t, ensure_ascii=False) + "\n" for t in tah), encoding="utf-8"
            )
            s, _ = puanla.puanla(ogeler, tah, bootstrap=0)
            m = s["genel"]["metrik"]
            print(f"öğretmen {ad:14s}: ÇD={m['cift_dogrulugu']:.3f} YY={m['yanlis_yurutme']:.3f} OÇ={m['olumsuzluk_cevirme']:.3f}",
                  flush=True)

    for uclu in a.tahmin_ek:
        ad, yol, yer_yol = uclu.split(":")
        ogeler = jsonl(KOK / yol)
        yerler = yerler_oku(KOK / yer_yol)
        tah = tahmin_al(model, tok, ogeler, lambda o, y=yerler: y, cihaz)
        (cikti / f"tahmin_{ad}.jsonl").write_text(
            "".join(json.dumps(t, ensure_ascii=False) + "\n" for t in tah), encoding="utf-8"
        )
        print(f"öğretmen ek tahmin yazıldı: {ad} ({len(tah)} öğe)", flush=True)


if __name__ == "__main__":
    main()
