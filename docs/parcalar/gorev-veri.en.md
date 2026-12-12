> English translation of [gorev-veri.md](gorev-veri.md). The Turkish original is authoritative.

Your task: write the DATASET section of the design document into the file docs/parcalar/01-veri.md. It must contain:
1. Closed action set and argument schema: for each action, the fields, units, the corresponding MAVLink command (verify the MAV_CMD names against the official MAVLink documentation), plus the "reject/ask again" output.
2. Taxonomy of suffix categories: negation, case suffixes (dative, ablative, locative, accusative), mood and ability (-ebil, -meli, -sin, -me), time and condition (-ince, -meden, -se), the question particle, number and measure expressions; for each category at least 4 real minimal pairs and the gold action of both members of each pair. Mark which pairs are safety-critical.
3. Item schema (JSON fields, pair ID, category, difficulty).
4. Generation method: templates plus morphological generation (vowel harmony, consonant softening, buffer consonants), vocabulary, colloquial and typo variations, human verification.
5. Splitting: preventing template and word leakage across the train, development and test split; an out-of-distribution test set.
6. Size targets and their rationale.
7. Known limitations and an explicit statement of the difference from TR-Robot-Komut (open and read that page).
Check the grammatical correctness of the Turkish examples one by one.
