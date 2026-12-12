#define _POSIX_C_SOURCE 200809L
#include "trdronek_mcu.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static TrdModel g_model;
static TrdArena g_arena;
static TrdOut g_out;

static uint8_t *read_all(const char *path, size_t *out_len) {
    FILE *f = fopen(path, "rb");
    if (!f) return NULL;
    fseek(f, 0, SEEK_END);
    long sz = ftell(f);
    if (sz < 0) { fclose(f); return NULL; }
    fseek(f, 0, SEEK_SET);
    uint8_t *buf = (uint8_t *)malloc((size_t)sz);
    if (!buf) { fclose(f); return NULL; }
    if (fread(buf, 1, (size_t)sz, f) != (size_t)sz) {
        free(buf); fclose(f); return NULL;
    }
    fclose(f);
    *out_len = (size_t)sz;
    return buf;
}

static int cmp_double(const void *a, const void *b) {
    double da = *(const double *)a;
    double db = *(const double *)b;
    return (da > db) - (da < db);
}

static double now_ms(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec * 1e3 + (double)ts.tv_nsec * 1e-6;
}

static int run_verify(const char *model_path, const char *in_path, const char *out_path, int reps) {
    size_t mlen = 0, ilen = 0;
    uint8_t *mblob = read_all(model_path, &mlen);
    if (!mblob) { fprintf(stderr, "model okunamadi: %s\n", model_path); return 2; }
    int rc = trd_load(&g_model, mblob, mlen);
    if (rc != 0) { fprintf(stderr, "trd_load hata: %d\n", rc); free(mblob); return 3; }

    uint8_t *iblob = read_all(in_path, &ilen);
    if (!iblob || ilen < 4) { fprintf(stderr, "girdi okunamadi: %s\n", in_path); free(mblob); return 4; }

    uint32_t N = 0;
    memcpy(&N, iblob, 4);
    FILE *fo = fopen(out_path, "wb");
    if (!fo) { fprintf(stderr, "cikti acilamadi: %s\n", out_path); free(mblob); free(iblob); return 5; }

    double *lat_ms = (double *)malloc((size_t)N * sizeof(double));
    uint64_t total_macs = 0;
    uint64_t total_T = 0;

    const uint8_t *p = iblob + 4;
    for (uint32_t i = 0; i < N; ++i) {
        int32_t T = 0, W = 0;
        memcpy(&T, p, 4); p += 4;
        memcpy(&W, p, 4); p += 4;
        const int32_t *ids = (const int32_t *)p; p += (size_t)T * 4u;
        const int32_t *widx = (const int32_t *)p; p += (size_t)T * 4u;
        const float *oz = (const float *)p; p += (size_t)T * TRD_OZ * 4u;
        const uint8_t *sonek = p; p += (size_t)T * TRD_SONEK_LEN;

        double t0 = now_ms();
        for (int r = 0; r < reps; ++r) {
            rc = trd_forward(&g_model, &g_arena, T, W, ids, widx, oz, sonek, &g_out);
            if (rc != 0) { fprintf(stderr, "forward hata %d (i=%u)\n", rc, i); return 6; }
        }
        double t1 = now_ms();
        lat_ms[i] = (t1 - t0) / (double)reps;
        total_macs += trd_mac_count(T, W);
        total_T += (uint64_t)T;

        fwrite(g_out.adim1,  sizeof(float), TRD_N_ADIM1, fo);
        fwrite(g_out.adim2,  sizeof(float), TRD_N_ADIM23, fo);
        fwrite(g_out.adim3,  sizeof(float), TRD_N_ADIM23, fo);
        fwrite(g_out.yon,    sizeof(float), 3 * TRD_N_YON, fo);
        fwrite(g_out.goreli, sizeof(float), 3 * TRD_N_GORELI, fo);
        fwrite(g_out.donus,  sizeof(float), 3 * TRD_N_DONUS, fo);
        fwrite(g_out.sozcuk, sizeof(float), (size_t)W * TRD_N_SOZCUK, fo);
    }
    fclose(fo);

    double sum_ms = 0.0;
    for (uint32_t i = 0; i < N; ++i) sum_ms += lat_ms[i];
    qsort(lat_ms, N, sizeof(double), cmp_double);
    double mean_ms = sum_ms / (double)N;
    double p50_ms = lat_ms[N / 2];
    double p95_ms = lat_ms[(N * 95) / 100];
    double p99_ms = lat_ms[(N * 99) / 100];
    double mean_macs = (double)total_macs / (double)N;
    double mean_T = (double)total_T / (double)N;

    printf("{\"N\":%u,\"flash_blob_bytes\":%zu,\"sram_arena_bytes\":%zu,\"sram_model_index_bytes\":%zu,"
           "\"sram_out_bytes\":%zu,\"mean_T\":%.2f,\"mean_macs\":%.0f,"
           "\"x86_mean_ms\":%.4f,\"x86_p50_ms\":%.4f,\"x86_p95_ms\":%.4f,\"x86_p99_ms\":%.4f}\n",
           N, mlen, sizeof(TrdArena), sizeof(TrdModel), sizeof(TrdOut),
           mean_T, mean_macs, mean_ms, p50_ms, p95_ms, p99_ms);

    free(lat_ms);
    free(iblob);
    free(mblob);
    return 0;
}

static int run_tok_test(const char *model_path, const char *tok_in_path) {
    size_t mlen = 0;
    uint8_t *mblob = read_all(model_path, &mlen);
    if (!mblob) return 2;
    if (trd_load(&g_model, mblob, mlen) != 0) { free(mblob); return 3; }

    FILE *fi = fopen(tok_in_path, "r");
    if (!fi) { free(mblob); return 4; }
    char line[512];
    int32_t ids[128];
    while (fgets(line, sizeof(line), fi)) {
        size_t l = strlen(line);
        while (l > 0 && (line[l - 1] == '\n' || line[l - 1] == '\r')) line[--l] = '\0';
        /* format: "<is_alpha>\t<pretoken>" */
        int is_alpha = (line[0] == '1');
        const char *tok = (l >= 2 && line[1] == '\t') ? (line + 2) : line;
        int n = (g_model.hdr.tok_type == TRD_TOK_BPE)
                ? trd_tok_bpe_pretoken(&g_model, tok, ids, 128)
                : trd_tok_ek2_greedy(&g_model, tok, is_alpha, ids, 128);
        for (int i = 0; i < n; ++i) {
            if (i) putchar(' ');
            printf("%d", ids[i]);
        }
        putchar('\n');
    }
    fclose(fi);
    free(mblob);
    return 0;
}

int main(int argc, char **argv) {
    if (argc >= 5 && strcmp(argv[1], "--verify") == 0) {
        int reps = (argc >= 6) ? atoi(argv[5]) : 3;
        if (reps < 1) reps = 1;
        return run_verify(argv[2], argv[3], argv[4], reps);
    }
    if (argc >= 4 && strcmp(argv[1], "--tok-test") == 0) {
        return run_tok_test(argv[2], argv[3]);
    }
    fprintf(stderr, "Kullanim:\n  %s --verify <model.tdk> <in.bin> <out.bin> [reps]\n"
                    "  %s --tok-test <model.tdk> <pretokens.tsv>\n", argv[0], argv[0]);
    return 1;
}
