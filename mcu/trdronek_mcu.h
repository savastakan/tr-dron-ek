#ifndef TRDRONEK_MCU_H
#define TRDRONEK_MCU_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#ifndef TRD_MAX_T
#define TRD_MAX_T 64
#endif
#ifndef TRD_MAX_W
#define TRD_MAX_W 48
#endif
#define TRD_V 4096
#define TRD_E 40
#define TRD_D 120
#define TRD_L 6
#define TRD_F 288
#define TRD_H 4
#define TRD_HD 30
#define TRD_OZ 8
#define TRD_CHAR_V 48
#define TRD_CHAR_D 12
#define TRD_SONEK_LEN 6

#define TRD_N_ADIM1 21
#define TRD_N_ADIM23 16
#define TRD_N_YON 7
#define TRD_N_GORELI 3
#define TRD_N_DONUS 3
#define TRD_N_SOZCUK 46

#define TRD_TOK_EK2 0
#define TRD_TOK_BPE 1

#define TRD_ID_PAD 0
#define TRD_ID_UNK 1
#define TRD_ID_CLS 2
#define TRD_ID_SEP 3

typedef struct {
    uint8_t magic[4];
    uint16_t version;
    uint16_t tok_type;
    uint16_t V, e, d, L, f, h;
    uint16_t oz_dim, char_vocab, char_dim, sonek_len;
    uint16_t n_merges, merge_base;
    uint32_t weights_bytes;
    uint32_t tok_vocab_bytes;
    uint32_t tok_merges_bytes;
    float T_cal;
    float esik;
} TrdHeader;

typedef struct {
    const int8_t *q;
    const uint8_t *s_f16; /* unaligned IEEE-754 fp16 scales */
    int out_dim;
    int in_dim;
} TrdMatI8;

typedef struct {
    const uint8_t *ln1_w, *ln1_b;
    TrdMatI8 qkv_w;
    const uint8_t *qkv_b;
    TrdMatI8 o_w;
    const uint8_t *o_b;
    const uint8_t *ln2_w, *ln2_b;
    TrdMatI8 f1_w;
    const uint8_t *f1_b;
    TrdMatI8 f2_w;
    const uint8_t *f2_b;
} TrdLayer;

typedef struct {
    TrdHeader hdr;
    /* XIP Flash pointers (zero RAM weight copy) */
    TrdMatI8 gom_w;
    TrdMatI8 gom_proj_w;
    const uint8_t *gom_proj_b;
    TrdMatI8 oz_proj_w;
    TrdMatI8 char_gom_w;
    TrdMatI8 char_proj_w;
    TrdLayer layers[TRD_L];
    const uint8_t *ln_w, *ln_b;
    const uint8_t *adim_sorgu; /* 3 * D fp16 */
    TrdMatI8 adim1_w; const uint8_t *adim1_b;
    TrdMatI8 adim2_w; const uint8_t *adim2_b;
    TrdMatI8 adim3_w; const uint8_t *adim3_b;
    TrdMatI8 yon_w;   const uint8_t *yon_b;
    const uint8_t *goreli_w, *goreli_b; /* 3 * D fp16 */
    const uint8_t *donus_w,  *donus_b;  /* 3 * D fp16 */
    TrdMatI8 sozcuk_w; const uint8_t *sozcuk_b;

    /* Tokenizer pointers in Flash */
    const char *tok_vocab;
    const uint8_t *tok_merges;
    uint32_t tok_offsets[TRD_V]; /* 16 KB offset index built once at init */
    uint8_t tok_lens[TRD_V];     /* 4 KB string length index */
} TrdModel;

/* Zero-malloc static SRAM activation workspace with lifetime-disjoint unions (~156 KB at MAX_T=64) */
typedef struct {
    float x[TRD_MAX_T][TRD_D];
    union {
        float norm[TRD_MAX_T][TRD_D];
        float attn_out[TRD_MAX_T][TRD_D];
    } u1;
    union {
        float qkv[TRD_MAX_T][3 * TRD_D];
        float soz_h[TRD_MAX_W][TRD_D];
    } u2;
    float scores[TRD_MAX_T];
    float ffn[TRD_F];
    float adim_h[3][TRD_D];
    int soz_cnt[TRD_MAX_W];
} TrdArena;

typedef struct {
    float adim1[TRD_N_ADIM1];
    float adim2[TRD_N_ADIM23];
    float adim3[TRD_N_ADIM23];
    float yon[3][TRD_N_YON];
    float goreli[3][TRD_N_GORELI];
    float donus[3][TRD_N_DONUS];
    float sozcuk[TRD_MAX_W][TRD_N_SOZCUK];
    int n_soz;
} TrdOut;

/* Loads flat .tdk flash blob into TrdModel (no weight copy, no malloc). Returns 0 on success. */
int trd_load(TrdModel *m, const uint8_t *blob, size_t blob_len);

/* Exact int8 forward pass matching GorevV4. Zero dynamic memory allocation. */
int trd_forward(
    const TrdModel *m,
    TrdArena *arena,
    int T,
    int n_soz,
    const int32_t *ids,
    const int32_t *widx,
    const float *oz,        /* T * 8 floats */
    const uint8_t *sonek,   /* T * 6 uint8s */
    TrdOut *out
);

/* Exact MAC count for a single forward pass of length T tokens, W words. */
uint64_t trd_mac_count(int T, int W);

/* Pure-C99 on-MCU tokenizers operating directly on Flash tokenizer table. */
int trd_tok_bpe_pretoken(const TrdModel *m, const char *utf8_tok, int32_t *out_ids, int max_out);
int trd_tok_ek2_greedy(const TrdModel *m, const char *utf8_tok, int is_alpha, int32_t *out_ids, int max_out);

#ifdef __cplusplus
}
#endif

#endif /* TRDRONEK_MCU_H */
