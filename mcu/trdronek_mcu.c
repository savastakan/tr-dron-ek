#include "trdronek_mcu.h"

#include <math.h>
#include <string.h>

/* IEEE-754 half-precision (uint16_t) -> float32 (alignment-safe) */
static inline float fp16_at(const uint8_t *p, int idx) {
    uint16_t h;
    memcpy(&h, p + (size_t)idx * 2u, 2u);
    uint32_t sign = ((uint32_t)(h & 0x8000u)) << 16;
    uint32_t exp = (h >> 10) & 0x1Fu;
    uint32_t mant = h & 0x03FFu;
    uint32_t f;
    if (exp == 0u) {
        if (mant == 0u) {
            f = sign;
        } else {
            exp = 1u;
            while ((mant & 0x0400u) == 0u) {
                mant <<= 1;
                exp--;
            }
            mant &= 0x03FFu;
            f = sign | ((exp + 112u) << 23) | (mant << 13);
        }
    } else if (exp == 31u) {
        f = sign | 0x7F800000u | (mant << 13);
    } else {
        f = sign | ((exp + 112u) << 23) | (mant << 13);
    }
    float res;
    memcpy(&res, &f, 4u);
    return res;
}

static inline uint16_t read_u16(const uint8_t *p) {
    uint16_t v;
    memcpy(&v, p, 2u);
    return v;
}

static inline uint32_t read_u32(const uint8_t *p) {
    uint32_t v;
    memcpy(&v, p, 4u);
    return v;
}

static inline float read_f32(const uint8_t *p) {
    float v;
    memcpy(&v, p, 4u);
    return v;
}

static const uint8_t *bind_i8(const uint8_t *cur, TrdMatI8 *mat, int out_dim, int in_dim) {
    mat->q = (const int8_t *)cur;
    cur += (size_t)out_dim * (size_t)in_dim;
    mat->s_f16 = cur;
    cur += (size_t)out_dim * 2u;
    mat->out_dim = out_dim;
    mat->in_dim = in_dim;
    return cur;
}

static const uint8_t *bind_f16(const uint8_t *cur, const uint8_t **ptr, int n) {
    *ptr = cur;
    return cur + (size_t)n * 2u;
}

int trd_load(TrdModel *m, const uint8_t *blob, size_t blob_len) {
    if (!m || !blob || blob_len < 52u) return -1;
    if (memcmp(blob, "TDK4", 4u) != 0) return -2;

    TrdHeader *h = &m->hdr;
    memcpy(h->magic, blob, 4u);
    h->version         = read_u16(blob + 4);
    h->tok_type        = read_u16(blob + 6);
    h->V               = read_u16(blob + 8);
    h->e               = read_u16(blob + 10);
    h->d               = read_u16(blob + 12);
    h->L               = read_u16(blob + 14);
    h->f               = read_u16(blob + 16);
    h->h               = read_u16(blob + 18);
    h->oz_dim          = read_u16(blob + 20);
    h->char_vocab      = read_u16(blob + 22);
    h->char_dim        = read_u16(blob + 24);
    h->sonek_len       = read_u16(blob + 26);
    h->n_merges        = read_u16(blob + 28);
    h->merge_base      = read_u16(blob + 30);
    h->weights_bytes   = read_u32(blob + 32);
    h->tok_vocab_bytes = read_u32(blob + 36);
    h->tok_merges_bytes= read_u32(blob + 40);
    h->T_cal           = read_f32(blob + 44);
    h->esik            = read_f32(blob + 48);

    if (h->version != 4 || h->V != TRD_V || h->e != TRD_E || h->d != TRD_D ||
        h->L != TRD_L || h->f != TRD_F || h->h != TRD_H || h->oz_dim != TRD_OZ ||
        h->char_vocab != TRD_CHAR_V || h->char_dim != TRD_CHAR_D || h->sonek_len != TRD_SONEK_LEN) {
        return -3;
    }
    size_t expected = 52u + (size_t)h->weights_bytes + (size_t)h->tok_vocab_bytes + (size_t)h->tok_merges_bytes;
    if (blob_len < expected) return -4;

    const uint8_t *cur = blob + 52u;
    cur = bind_i8(cur, &m->gom_w, TRD_V, TRD_E);
    cur = bind_i8(cur, &m->gom_proj_w, TRD_D, TRD_E);
    cur = bind_f16(cur, &m->gom_proj_b, TRD_D);
    cur = bind_i8(cur, &m->oz_proj_w, TRD_D, TRD_OZ);
    cur = bind_i8(cur, &m->char_gom_w, TRD_CHAR_V, TRD_CHAR_D);
    cur = bind_i8(cur, &m->char_proj_w, TRD_D, TRD_SONEK_LEN * TRD_CHAR_D);

    for (int i = 0; i < TRD_L; ++i) {
        TrdLayer *ly = &m->layers[i];
        cur = bind_f16(cur, &ly->ln1_w, TRD_D);
        cur = bind_f16(cur, &ly->ln1_b, TRD_D);
        cur = bind_i8(cur, &ly->qkv_w, 3 * TRD_D, TRD_D);
        cur = bind_f16(cur, &ly->qkv_b, 3 * TRD_D);
        cur = bind_i8(cur, &ly->o_w, TRD_D, TRD_D);
        cur = bind_f16(cur, &ly->o_b, TRD_D);
        cur = bind_f16(cur, &ly->ln2_w, TRD_D);
        cur = bind_f16(cur, &ly->ln2_b, TRD_D);
        cur = bind_i8(cur, &ly->f1_w, TRD_F, TRD_D);
        cur = bind_f16(cur, &ly->f1_b, TRD_F);
        cur = bind_i8(cur, &ly->f2_w, TRD_D, TRD_F);
        cur = bind_f16(cur, &ly->f2_b, TRD_D);
    }

    cur = bind_f16(cur, &m->ln_w, TRD_D);
    cur = bind_f16(cur, &m->ln_b, TRD_D);
    cur = bind_f16(cur, &m->adim_sorgu, 3 * TRD_D);
    cur = bind_i8(cur, &m->adim1_w, TRD_N_ADIM1, TRD_D);
    cur = bind_f16(cur, &m->adim1_b, TRD_N_ADIM1);
    cur = bind_i8(cur, &m->adim2_w, TRD_N_ADIM23, TRD_D);
    cur = bind_f16(cur, &m->adim2_b, TRD_N_ADIM23);
    cur = bind_i8(cur, &m->adim3_w, TRD_N_ADIM23, TRD_D);
    cur = bind_f16(cur, &m->adim3_b, TRD_N_ADIM23);
    cur = bind_i8(cur, &m->yon_w, TRD_N_YON, TRD_D);
    cur = bind_f16(cur, &m->yon_b, TRD_N_YON);
    cur = bind_f16(cur, &m->goreli_w, TRD_N_GORELI * TRD_D);
    cur = bind_f16(cur, &m->goreli_b, TRD_N_GORELI);
    cur = bind_f16(cur, &m->donus_w, TRD_N_DONUS * TRD_D);
    cur = bind_f16(cur, &m->donus_b, TRD_N_DONUS);
    cur = bind_i8(cur, &m->sozcuk_w, TRD_N_SOZCUK, TRD_D);
    cur = bind_f16(cur, &m->sozcuk_b, TRD_N_SOZCUK);

    if ((size_t)(cur - (blob + 52u)) != (size_t)h->weights_bytes) return -5;

    m->tok_vocab = (const char *)cur;
    m->tok_merges = cur + (size_t)h->tok_vocab_bytes;

    /* Index Flash tokenizer offsets once */
    uint32_t pos = 0;
    for (int i = 0; i < TRD_V; ++i) {
        if (pos >= h->tok_vocab_bytes) return -6;
        m->tok_offsets[i] = pos;
        uint32_t len = 0;
        while (pos + len < h->tok_vocab_bytes && m->tok_vocab[pos + len] != '\0') {
            len++;
        }
        m->tok_lens[i] = (uint8_t)(len > 255u ? 255u : len);
        pos += len + 1u;
    }
    return 0;
}

static void matvec_i8(
    const TrdMatI8 *w,
    const uint8_t *bias_f16,
    const float *x,
    float *out,
    int accumulate
) {
    const int O = w->out_dim;
    const int I = w->in_dim;
    for (int o = 0; o < O; ++o) {
        const int8_t *row = w->q + (size_t)o * (size_t)I;
        float acc = 0.0f;
        for (int i = 0; i < I; ++i) {
            acc += (float)row[i] * x[i];
        }
        float val = acc * fp16_at(w->s_f16, o);
        if (bias_f16) val += fp16_at(bias_f16, o);
        if (accumulate) out[o] += val;
        else out[o] = val;
    }
}

static void matvec_f16(
    const uint8_t *w_f16,
    const uint8_t *bias_f16,
    int O,
    int I,
    const float *x,
    float *out
) {
    for (int o = 0; o < O; ++o) {
        int base = o * I;
        float acc = 0.0f;
        for (int i = 0; i < I; ++i) {
            acc += fp16_at(w_f16, base + i) * x[i];
        }
        if (bias_f16) acc += fp16_at(bias_f16, o);
        out[o] = acc;
    }
}

static void layernorm(const float *x, const uint8_t *w_f16, const uint8_t *b_f16, float *y) {
    float mean = 0.0f;
    for (int i = 0; i < TRD_D; ++i) mean += x[i];
    mean /= (float)TRD_D;

    float var = 0.0f;
    for (int i = 0; i < TRD_D; ++i) {
        float d = x[i] - mean;
        var += d * d;
    }
    var /= (float)TRD_D;
    float inv = 1.0f / sqrtf(var + 1e-5f);
    for (int i = 0; i < TRD_D; ++i) {
        y[i] = (x[i] - mean) * inv * fp16_at(w_f16, i) + fp16_at(b_f16, i);
    }
}

static inline float gelu_exact(float z) {
    return 0.5f * z * (1.0f + erff(z * 0.7071067811865475244f));
}

static void softmax_inplace(float *v, int n) {
    float mx = v[0];
    for (int i = 1; i < n; ++i) {
        if (v[i] > mx) mx = v[i];
    }
    float sum = 0.0f;
    for (int i = 0; i < n; ++i) {
        v[i] = expf(v[i] - mx);
        sum += v[i];
    }
    float inv = 1.0f / sum;
    for (int i = 0; i < n; ++i) v[i] *= inv;
}

static void apply_rope_vec(float *vec, int pos) {
    for (int m = 0; m < TRD_HD / 2; ++m) {
        float freq = 1.0f / powf(10000.0f, (float)(2 * m) / (float)TRD_HD);
        float ang = (float)pos * freq;
        float c = cosf(ang);
        float s = sinf(ang);
        float x1 = vec[2 * m];
        float x2 = vec[2 * m + 1];
        vec[2 * m]     = x1 * c - x2 * s;
        vec[2 * m + 1] = x1 * s + x2 * c;
    }
}

int trd_forward(
    const TrdModel *m,
    TrdArena *a,
    int T,
    int n_soz,
    const int32_t *ids,
    const int32_t *widx,
    const float *oz,
    const uint8_t *sonek,
    TrdOut *out
) {
    if (!m || !a || !out || T <= 0 || T > TRD_MAX_T || n_soz <= 0 || n_soz > TRD_MAX_W) {
        return -1;
    }

    /* 1) Factorized token embedding + 8 surface features + 6-char suffix embedding */
    float g[TRD_E];
    float cg[TRD_SONEK_LEN * TRD_CHAR_D];
    for (int t = 0; t < T; ++t) {
        int id = ids[t];
        if (id < 0 || id >= TRD_V) id = TRD_ID_UNK;
        const int8_t *grow = m->gom_w.q + (size_t)id * (size_t)TRD_E;
        float gs = fp16_at(m->gom_w.s_f16, id);
        for (int j = 0; j < TRD_E; ++j) g[j] = (float)grow[j] * gs;
        matvec_i8(&m->gom_proj_w, m->gom_proj_b, g, a->x[t], 0);

        if (oz) {
            matvec_i8(&m->oz_proj_w, NULL, oz + (size_t)t * TRD_OZ, a->x[t], 1);
        }
        if (sonek) {
            const uint8_t *sn = sonek + (size_t)t * TRD_SONEK_LEN;
            for (int c = 0; c < TRD_SONEK_LEN; ++c) {
                int cid = sn[c];
                if (cid >= TRD_CHAR_V) cid = 1;
                const int8_t *crow = m->char_gom_w.q + (size_t)cid * (size_t)TRD_CHAR_D;
                float cs = fp16_at(m->char_gom_w.s_f16, cid);
                for (int j = 0; j < TRD_CHAR_D; ++j) {
                    cg[c * TRD_CHAR_D + j] = (float)crow[j] * cs;
                }
            }
            matvec_i8(&m->char_proj_w, NULL, cg, a->x[t], 1);
        }
    }

    /* 2) 6 Transformer blocks (Pre-LN, 4-head RoPE attention, GELU FFN) */
    const float inv_sqrt_hd = 1.0f / sqrtf((float)TRD_HD);
    for (int l = 0; l < TRD_L; ++l) {
        const TrdLayer *ly = &m->layers[l];
        for (int t = 0; t < T; ++t) {
            layernorm(a->x[t], ly->ln1_w, ly->ln1_b, a->u1.norm[t]);
            matvec_i8(&ly->qkv_w, ly->qkv_b, a->u1.norm[t], a->u2.qkv[t], 0);
            for (int h = 0; h < TRD_H; ++h) {
                apply_rope_vec(&a->u2.qkv[t][0 * TRD_D + h * TRD_HD], t);
                apply_rope_vec(&a->u2.qkv[t][1 * TRD_D + h * TRD_HD], t);
            }
        }

        for (int t1 = 0; t1 < T; ++t1) {
            for (int h = 0; h < TRD_H; ++h) {
                const float *q = &a->u2.qkv[t1][0 * TRD_D + h * TRD_HD];
                for (int t2 = 0; t2 < T; ++t2) {
                    const float *k = &a->u2.qkv[t2][1 * TRD_D + h * TRD_HD];
                    float dot = 0.0f;
                    for (int j = 0; j < TRD_HD; ++j) dot += q[j] * k[j];
                    a->scores[t2] = dot * inv_sqrt_hd;
                }
                softmax_inplace(a->scores, T);
                float *dst = &a->u1.attn_out[t1][h * TRD_HD];
                for (int j = 0; j < TRD_HD; ++j) dst[j] = 0.0f;
                for (int t2 = 0; t2 < T; ++t2) {
                    float w = a->scores[t2];
                    const float *v = &a->u2.qkv[t2][2 * TRD_D + h * TRD_HD];
                    for (int j = 0; j < TRD_HD; ++j) dst[j] += w * v[j];
                }
            }
            matvec_i8(&ly->o_w, ly->o_b, a->u1.attn_out[t1], a->x[t1], 1);
        }

        for (int t = 0; t < T; ++t) {
            layernorm(a->x[t], ly->ln2_w, ly->ln2_b, a->u1.norm[t]);
            matvec_i8(&ly->f1_w, ly->f1_b, a->u1.norm[t], a->ffn, 0);
            for (int j = 0; j < TRD_F; ++j) a->ffn[j] = gelu_exact(a->ffn[j]);
            matvec_i8(&ly->f2_w, ly->f2_b, a->ffn, a->x[t], 1);
        }
    }

    /* 3) Final LayerNorm (stored in a->u1.norm[t]) */
    for (int t = 0; t < T; ++t) {
        layernorm(a->x[t], m->ln_w, m->ln_b, a->u1.norm[t]);
    }

    /* 4) 3-step attention pooling + CLS residual */
    const float inv_sqrt_d = 1.0f / sqrtf((float)TRD_D);
    for (int k = 0; k < 3; ++k) {
        int qbase = k * TRD_D;
        for (int t = 0; t < T; ++t) {
            float dot = 0.0f;
            for (int j = 0; j < TRD_D; ++j) {
                dot += a->u1.norm[t][j] * fp16_at(m->adim_sorgu, qbase + j);
            }
            a->scores[t] = dot * inv_sqrt_d;
        }
        softmax_inplace(a->scores, T);
        for (int j = 0; j < TRD_D; ++j) a->adim_h[k][j] = a->u1.norm[0][j];
        for (int t = 0; t < T; ++t) {
            float w = a->scores[t];
            for (int j = 0; j < TRD_D; ++j) a->adim_h[k][j] += w * a->u1.norm[t][j];
        }
    }

    /* 5) Word mean pooling (stored in u2.soz_h; u2.qkv is dead) */
    for (int w = 0; w < n_soz; ++w) {
        a->soz_cnt[w] = 0;
        for (int j = 0; j < TRD_D; ++j) a->u2.soz_h[w][j] = 0.0f;
    }
    for (int t = 0; t < T; ++t) {
        int wi = widx[t];
        if (wi >= 0 && wi < n_soz) {
            a->soz_cnt[wi]++;
            for (int j = 0; j < TRD_D; ++j) a->u2.soz_h[wi][j] += a->u1.norm[t][j];
        }
    }
    for (int w = 0; w < n_soz; ++w) {
        if (a->soz_cnt[w] > 1) {
            float inv = 1.0f / (float)a->soz_cnt[w];
            for (int j = 0; j < TRD_D; ++j) a->u2.soz_h[w][j] *= inv;
        }
    }

    /* 6) 7 Task Heads */
    matvec_i8(&m->adim1_w, m->adim1_b, a->adim_h[0], out->adim1, 0);
    matvec_i8(&m->adim2_w, m->adim2_b, a->adim_h[1], out->adim2, 0);
    matvec_i8(&m->adim3_w, m->adim3_b, a->adim_h[2], out->adim3, 0);
    for (int k = 0; k < 3; ++k) {
        matvec_i8(&m->yon_w, m->yon_b, a->adim_h[k], out->yon[k], 0);
        matvec_f16(m->goreli_w, m->goreli_b, TRD_N_GORELI, TRD_D, a->adim_h[k], out->goreli[k]);
        matvec_f16(m->donus_w,  m->donus_b,  TRD_N_DONUS,  TRD_D, a->adim_h[k], out->donus[k]);
    }
    for (int w = 0; w < n_soz; ++w) {
        matvec_i8(&m->sozcuk_w, m->sozcuk_b, a->u2.soz_h[w], out->sozcuk[w], 0);
    }
    out->n_soz = n_soz;
    return 0;
}

uint64_t trd_mac_count(int T, int W) {
    uint64_t t = (uint64_t)T;
    uint64_t w = (uint64_t)W;
    /* Embedding proj + oz_proj + char_proj */
    uint64_t emb = t * (TRD_D * TRD_E + TRD_D * TRD_OZ + TRD_D * (TRD_SONEK_LEN * TRD_CHAR_D));
    /* 6 layers: qkv(3d*d) + o(d*d) + f1(f*d) + f2(d*f) per token + attention (2 * h * T^2 * hd) */
    uint64_t layer_lin = (uint64_t)TRD_L * t * (3u * TRD_D * TRD_D + TRD_D * TRD_D + 2u * TRD_D * TRD_F);
    uint64_t layer_att = (uint64_t)TRD_L * (2u * t * t * TRD_D);
    /* Pooling + heads */
    uint64_t pool = 3u * t * TRD_D * 2u;
    uint64_t heads = (uint64_t)(TRD_N_ADIM1 + TRD_N_ADIM23 + TRD_N_ADIM23 +
                                3 * (TRD_N_YON + TRD_N_GORELI + TRD_N_DONUS)) * TRD_D
                     + w * TRD_N_SOZCUK * TRD_D;
    return emb + layer_lin + layer_att + pool + heads;
}

/* ---------- Compact Pure-C99 On-MCU Tokenizers ---------- */

static int vocab_find_slice(const TrdModel *m, const char *s, size_t len, int max_id) {
    if (len > 255u) return -1;
    int lim = max_id > 0 && max_id < TRD_V ? max_id : TRD_V;
    for (int i = 0; i < lim; ++i) {
        if ((size_t)m->tok_lens[i] == len &&
            memcmp(m->tok_vocab + m->tok_offsets[i], s, len) == 0) {
            return i;
        }
    }
    return -1;
}

static int vocab_find_hashpref(const TrdModel *m, const char *s, size_t len) {
    if (len + 2u > 255u) return -1;
    for (int i = 0; i < TRD_V; ++i) {
        if ((size_t)m->tok_lens[i] == len + 2u) {
            const char *v = m->tok_vocab + m->tok_offsets[i];
            if (v[0] == '#' && v[1] == '#' && memcmp(v + 2, s, len) == 0) {
                return i;
            }
        }
    }
    return -1;
}

static size_t utf8_char_len(unsigned char c) {
    if ((c & 0x80u) == 0u) return 1u;
    if ((c & 0xE0u) == 0xC0u) return 2u;
    if ((c & 0xF0u) == 0xE0u) return 3u;
    if ((c & 0xF8u) == 0xF0u) return 4u;
    return 1u;
}

int trd_tok_bpe_pretoken(const TrdModel *m, const char *utf8_tok, int32_t *out_ids, int max_out) {
    if (!m || m->hdr.tok_type != TRD_TOK_BPE || !utf8_tok || max_out <= 0) return -1;
    int32_t seq[128];
    int n = 0;
    size_t slen = strlen(utf8_tok);
    size_t pos = 0;
    int base = (int)m->hdr.merge_base;
    while (pos < slen && n < 128) {
        size_t cl = utf8_char_len((unsigned char)utf8_tok[pos]);
        if (pos + cl > slen) cl = slen - pos;
        int id = vocab_find_slice(m, utf8_tok + pos, cl, base);
        seq[n++] = (id >= 0) ? id : TRD_ID_UNK;
        pos += cl;
    }

    int n_merges = (int)m->hdr.n_merges;
    while (n >= 2) {
        int best_rank = n_merges;
        for (int i = 0; i + 1 < n; ++i) {
            uint16_t a = (uint16_t)seq[i];
            uint16_t b = (uint16_t)seq[i + 1];
            for (int r = 0; r < best_rank; ++r) {
                uint16_t ma = read_u16(m->tok_merges + (size_t)r * 4u);
                uint16_t mb = read_u16(m->tok_merges + (size_t)r * 4u + 2u);
                if (ma == a && mb == b) {
                    best_rank = r;
                    break;
                }
            }
        }
        if (best_rank == n_merges) break;
        uint16_t ma = read_u16(m->tok_merges + (size_t)best_rank * 4u);
        uint16_t mb = read_u16(m->tok_merges + (size_t)best_rank * 4u + 2u);
        int32_t merged = base + best_rank;
        int dst = 0;
        for (int i = 0; i < n; ++i) {
            if (i + 1 < n && seq[i] == (int32_t)ma && seq[i + 1] == (int32_t)mb) {
                seq[dst++] = merged;
                i++;
            } else {
                seq[dst++] = seq[i];
            }
        }
        n = dst;
    }

    int out_n = n < max_out ? n : max_out;
    for (int i = 0; i < out_n; ++i) out_ids[i] = seq[i];
    return out_n;
}

int trd_tok_ek2_greedy(const TrdModel *m, const char *utf8_tok, int is_alpha, int32_t *out_ids, int max_out) {
    if (!m || m->hdr.tok_type != TRD_TOK_EK2 || !utf8_tok || max_out <= 0) return -1;
    size_t slen = strlen(utf8_tok);
    if (!is_alpha) {
        int id = vocab_find_slice(m, utf8_tok, slen, TRD_V);
        out_ids[0] = (id >= 0) ? id : TRD_ID_UNK;
        return 1;
    }

    /* Split into UTF-8 character byte offsets */
    size_t offs[129];
    int n_ch = 0;
    size_t p = 0;
    while (p < slen && n_ch < 128) {
        offs[n_ch++] = p;
        size_t cl = utf8_char_len((unsigned char)utf8_tok[p]);
        p += (p + cl <= slen) ? cl : (slen - p);
    }
    offs[n_ch] = slen;

    int out_n = 0;
    int i = 0;
    while (i < n_ch && out_n < max_out) {
        int found = -1;
        int best_j = i + 1;
        for (int j = n_ch; j > i; --j) {
            size_t b0 = offs[i];
            size_t blen = offs[j] - b0;
            int id = (i == 0) ? vocab_find_slice(m, utf8_tok + b0, blen, TRD_V)
                              : vocab_find_hashpref(m, utf8_tok + b0, blen);
            if (id >= 0) {
                found = id;
                best_j = j;
                break;
            }
        }
        out_ids[out_n++] = (found >= 0) ? found : TRD_ID_UNK;
        i = best_j;
    }
    return out_n;
}
