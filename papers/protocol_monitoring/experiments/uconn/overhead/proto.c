/* Experiment 4c (2026-10-30): C port of the one-step CCCV monitor of one_step.py (proto) for overhead measurement.
 * Same per-sample logic and constants; the confirmation buffer holds at most MAXBUF samples (the first CONFIRM_S
 * seconds of a charge). Input (binary, little endian): int32 n_charges, then per charge: double C, double confirm,
 * int32 n, n x (double t, double V, double I). Output: one line per charge, "obligation:time" pairs in order.
 * usage: proto in.bin out.txt [repeats]   (prints ns per sample and the state size to stderr)
 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define C_NOM 1.2
#define GAP_S 60.0
#define VLIM 3.59
#define V_LOW 3.585
#define ICUT 0.05
#define CUT_TOL 0.01
#define MAXBUF 64

enum { LEVEL, CCHELD, CVHELD, CVMONO, OVERRUN, GAP, ENDCV, ENDCUT, NOBL };
static const char *NAMES[NOBL] = {"levelDeclared", "ccHeld", "cvHeld", "cvMonotone", "cutoffOverrun",
                                  "noDataGap", "endBeforeCv", "endAtCutoff"};

typedef struct {
    double C, bc, b1, confirm, t_start, t_prev, imin, i_last;
    double run_out, run_low, run_up, run_over;   /* NAN when no run is open */
    double buf[MAXBUF];
    int nbuf, k, cv, conf;
    unsigned seen;
    double vt[NOBL];
    int order[NOBL], nord;
} Mon;

static double band(double C) { return fmax(0.03 * C, 0.05 * C_NOM); }

static void viol(Mon *m, int p, double t) {
    if (!(m->seen & (1u << p))) { m->seen |= 1u << p; m->vt[p] = t; m->order[m->nord++] = p; }
}

static int cmp(const void *a, const void *b) {
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

static double median(double *a, int n) {
    double s[MAXBUF];
    memcpy(s, a, n * sizeof(double));
    qsort(s, n, sizeof(double), cmp);
    return n % 2 ? s[n / 2] : 0.5 * (s[n / 2 - 1] + s[n / 2]);
}

static void init(Mon *m, double C, double confirm) {
    memset(m, 0, sizeof *m);
    m->C = C; m->bc = band(C); m->b1 = band(C_NOM); m->confirm = confirm;
    m->run_out = m->run_low = m->run_up = m->run_over = NAN;
    m->imin = INFINITY;
}

static void step(Mon *m, double t, double v, double i) {
    if (m->k == 0) m->t_start = t;
    if (m->k && t - m->t_prev > GAP_S) viol(m, GAP, t);
    m->t_prev = t; m->i_last = i;
    if (!m->conf) {
        if (m->k && m->nbuf < MAXBUF) m->buf[m->nbuf++] = i;      /* samples after the start, up to t */
        if (t - m->t_start >= m->confirm) {
            m->conf = 1;
            double lv = m->k ? median(m->buf, m->nbuf) : i;
            if (fabs(lv - m->C) > m->bc) viol(m, LEVEL, t);
        }
    }
    m->k++;
    if (!m->cv && v >= VLIM) { m->cv = 1; m->imin = i; }
    if (!m->cv) {
        if (fabs(i - m->C) > m->bc) {
            if (isnan(m->run_out)) m->run_out = t;
            if (t - m->run_out >= m->confirm) viol(m, CCHELD, t);
        } else m->run_out = NAN;
        return;
    }
    if (i < m->imin) m->imin = i;
    if (v < V_LOW && i > ICUT + CUT_TOL) {
        if (isnan(m->run_low)) m->run_low = t;
        if (t - m->run_low >= m->confirm) viol(m, CVHELD, t);
    } else m->run_low = NAN;
    if (i > m->imin + m->b1) {
        if (isnan(m->run_up)) m->run_up = t;
        if (t - m->run_up >= m->confirm) viol(m, CVMONO, t);
    } else m->run_up = NAN;
    if (i < ICUT - CUT_TOL) {
        if (isnan(m->run_over)) m->run_over = t;
        if (t - m->run_over >= m->confirm) viol(m, OVERRUN, t);
    } else m->run_over = NAN;
}

static void finish(Mon *m) {
    if (!m->cv) viol(m, ENDCV, m->t_prev);
    else if (m->i_last > ICUT + CUT_TOL) viol(m, ENDCUT, m->t_prev);
}

static double now(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + 1e-9 * ts.tv_nsec;
}

int main(int argc, char **argv) {
    if (argc < 3) { fprintf(stderr, "usage: proto in.bin out.txt [repeats]\n"); return 2; }
    int reps = argc > 3 ? atoi(argv[3]) : 20;
    FILE *f = fopen(argv[1], "rb");
    int nc; fread(&nc, 4, 1, f);
    double *Cs = malloc(nc * sizeof(double)), *cf = malloc(nc * sizeof(double));
    int *ns = malloc(nc * sizeof(int));
    double **X = malloc(nc * sizeof(double *));
    long total = 0;
    for (int c = 0; c < nc; c++) {
        fread(&Cs[c], 8, 1, f); fread(&cf[c], 8, 1, f); fread(&ns[c], 4, 1, f);
        X[c] = malloc(3 * ns[c] * sizeof(double));
        fread(X[c], 8, 3 * ns[c], f);
        total += ns[c];
    }
    fclose(f);
    FILE *o = fopen(argv[2], "w");
    Mon m;
    for (int c = 0; c < nc; c++) {
        init(&m, Cs[c], cf[c]);
        for (int k = 0; k < ns[c]; k++) step(&m, X[c][3 * k], X[c][3 * k + 1], X[c][3 * k + 2]);
        finish(&m);
        for (int j = 0; j < m.nord; j++) fprintf(o, "%s%s:%.3f", j ? " " : "", NAMES[m.order[j]], m.vt[m.order[j]]);
        fprintf(o, "\n");
    }
    fclose(o);
    volatile unsigned sink = 0;
    double best = INFINITY;
    for (int r = 0; r < reps; r++) {
        double t0 = now();
        for (int c = 0; c < nc; c++) {
            init(&m, Cs[c], cf[c]);
            for (int k = 0; k < ns[c]; k++) step(&m, X[c][3 * k], X[c][3 * k + 1], X[c][3 * k + 2]);
            finish(&m);
            sink += m.seen;
        }
        double dt = now() - t0;
        if (dt < best) best = dt;
    }
    fprintf(stderr, "charges %d samples %ld best of %d: %.2f ns/sample; state %zu bytes\n",
            nc, total, reps, 1e9 * best / total, sizeof(Mon));
    return 0;
}
