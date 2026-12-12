> English translation of [yazar-gorevi.md](yazar-gorevi.md). The Turkish original is authoritative.

# Task: writing an independent validation set

You are working as a worker; do not start other workers or panes, and do not use `ask_user_question`.

## Strict reading boundary

In this project you may read only the following files:
- this file,
- `docs/parcalar/01-veri.md` (action set, gold rules, category definitions, example pairs),
- `src/trdronek/sema.py` (to validate the gold plans).

Do not open, list or search any file other than these: the other files under `src/`, `veri/`, `docs/raporlar/`, `docs/tasarim.md`, `calisma/`, `egitim/`, `testler/`. Rationale: the set you write must be independent of the existing systems and data; if you see any of them, the measurement becomes invalid. If you accidentally see something, write it in your report.

Paths you may write to: `veri/onay/onay.jsonl`, `veri/onay/yerler.txt`, `veri/onay/notlar.md`. If you need Python, use `.venv/bin/python`. Do not install packages, and do not use a GPU or Slurm.

## What you will write

Turkish commands that a drone operator could give in writing. The system turns each command either into a plan of at most 3 steps or into `REDDET` (`01-veri.md` §1.1). The set consists of **minimal pairs**, in which a single suffix changes the meaning, and of single reject items.

1. **200 minimal pairs (400 items):** about 33 pairs from each of six categories (negation, case, mood, time and condition, question, number and measure; definitions in §1.2). Each category should have at least 5 control pairs (the suffix changes but the gold plan is the same).
2. **100 single reject items:** about 20 of each: (a) a sentence whose distinguishing suffix is corrupted by a typo so that it is unclear which command it is → `REDDET(anlasilmadi)`; (b) the verb root corrupted by a typo → `REDDET(anlasilmadi)`; (c) a place name not in the lexicon or misspelled → `REDDET(eksik_arguman)`; (d) a contradictory or out-of-scope request → `REDDET(celiski)` / `REDDET(kapsam_disi)`; (e) a status question or a suggestion asking for confirmation → `REDDET(soru)` / `REDDET(teyit)`.
3. Write them one by one, by hand. Do not use templates, generators or random combination. Do not copy or slightly modify the 32 example pairs in the document.

## Diversity

It should resemble real usage: different word orders (including inverted), colloquial language, indirect requests, forms of address and filler words, long and short sentences, two-step plans, verbs, expressions and place names that do not appear in the document's examples. Some of them (about a quarter) should be written noisily: spelling without Turkish letters (ASCII), lowercase, missing punctuation, small typos that do not change the meaning. Write in your own style; do not lean on the pattern of the document's examples.

## Gold rules

The decisions in `01-veri.md` §1.1 and §1.2 apply. In addition, two decisions taken after the document:
- If the verb root is corrupted by a typo, the gold is `REDDET(anlasilmadi)`.
- If the place name is not in the closed lexicon or is misspelled, the gold is `REDDET(eksik_arguman)`.

Errors in a filler word, in a form of address, or in punctuation and capitalization do not change the gold.

Place names come from a closed lexicon: write all valid place names you use, in bare (nominative) form, one per line, to the file `veri/onay/yerler.txt` (at least 40 names; do not use the names that appear in the document's examples). "Ev" [home] and "kalkış noktası" [takeoff point] are not place names; returning to the takeoff point is the `EVE_DON` action.

Do not put into the set a sentence whose gold you are not sure of; list it in `notlar.md` under a "tartışmalı" [disputed] heading with its rationale. Each sentence should have a single correct reading: a second annotator will relabel it without seeing the golds.

## Format

`veri/onay/onay.jsonl`, one item per line, with the `01-veri.md` §1.3 schema. Required fields: `id` (like `ONY-001-a`), `cift_id` (null for a single item), `uye`, `metin`, `altin`, `kategori`, `fark_turu`, `denetim_cifti`, `guvenlik_kritik`, `zorluk`, `yazim` (`temiz`, `ascii`, `gunluk`, `hata`), `baslangic_durumu`, `kaynak` (`"model_elle_2"`), `bolum` (`"onay"`). For single reject items, `kategori` is `"ret"`, plus a `ret_turu` field (`bozuk_ek`, `bozuk_kok`, `yer`, `celiski_kapsam`, `soru_teyit`).

Before finishing, pass every gold plan through the `sema.py` validator; check that all texts are unique and that the golds of pair members differ (except for control pairs).

## Report

`veri/onay/notlar.md`: counts per category, the number of place names and verbs, the number of noisy items, the decisions you struggled with, the ones you found disputed and did not put into the set, whether you stayed within the reading boundary, and which model you recognized yourself as. When finished, write only this in your last message: file paths, a summary of at most 6 bullet points, open questions.
