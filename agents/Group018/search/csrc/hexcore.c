/*
 * hexcore.c - Group 18's compiled MCTS core (issues #29-#35).
 *
 * The same UCT MCTS as search/mcts.py, written in C so it runs about 10-40x
 * faster per thread, and on several threads at once. Python calls it through
 * ctypes (search/ccore.py); if the library is missing, Python mcts.py is used.
 *
 * Board: 121 int8 cells, index = x * 11 + y, 0 empty, 1 Red, 2 Blue.
 * Red joins row 0 to row 10; Blue joins column 0 to column 10.
 *
 * What it adds on top of mcts.py:
 *   #29 fast rollouts       - flat arrays, xorshift RNG, no Python objects
 *   #31 flat bridge rollout - save_bridge from knowledge/bridges.py as a
 *                             precomputed table (same answers, same order)
 *   #30 root parallelism    - each thread grows its own tree; root visit
 *                             counts are summed at the end (Chaslot 2008)
 *   #32 extend-on-unstable  - if the most-visited move is not the best by
 *                             win rate, search a bit longer (MoHex 2.0)
 *   #33 RAVE / AMAF         - optional, off by default
 *   #34 tree reuse          - keep the subtree after our move + their reply
 *   #35 root priors         - progressive bias w * p / (n + 1) at the root
 *
 * MoHex mode (F_MOHEX, issue #38), after Huang et al. 2013 "MoHex 2.0" and
 * the Fuego/Benzene UCT defaults it describes:
 *   - children are all created at once, after EXPAND_THRESHOLD visits
 *   - each new child starts with a RAVE value of 0.5 over 8 virtual games
 *   - value = w * RAVE + (1 - w) * (Q + c * sqrt(ln N / n)), Fuego weight
 *     w = r / (n * (1/RAVE_INIT + r/RAVE_FINAL) + r); MoHex uses c = 0
 *   - unvisited, no RAVE: first-play urgency
 *   - progressive bias c_pb * rho / sqrt(n + 1), rho = pattern prior (our
 *     own weights, trained by bench/train_patterns.py; uniform if none)
 *
 * Build: see agents/Group018/build.sh. Valid C99 and C++.
 */
#include <math.h>
#include <stdio.h>
#include <pthread.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define SIZE 11
#define CELLS 121
#define EMPTY 0
#define RED 1
#define BLUE 2
#define MAXT 16
#define POOL_CAP (1 << 23) /* nodes per thread (virtual memory; only touched pages count) */

#define F_BRIDGE 1
#define F_RAVE 2
#define F_EXTEND 4
#define F_REUSE 8
#define F_MOHEX 16
#define F_NET 32

/* ---------------------------------------------------------------- tables */

/* Neighbour order = knowledge/grid.py DIRS, so bridge answers match Python. */
static const int DX[6] = {-1, -1, 0, 1, 1, 0};
static const int DY[6] = {0, 1, 1, 0, -1, -1};
/* knowledge/bridges.py BRIDGES: partner offset, carrier 1, carrier 2 */
static const int BR[6][6] = {
    {-2, 1, -1, 0, -1, 1}, {-1, 2, -1, 1, 0, 1}, {1, 1, 0, 1, 1, 0},
    {2, -1, 1, 0, 1, -1},  {1, -2, 1, -1, 0, -1}, {-1, -1, 0, -1, -1, 0}};

static int8_t NB[CELLS][6];
static int8_t NBN[CELLS];

/* A save rule: "if a (and b, unless b < 0) are mine and reply is empty,
   play reply". Rules for each (colour, cut cell) are in save_bridge order. */
typedef struct {
    int8_t a, b, reply;
} SaveRule;
static SaveRule RULES[3][CELLS][32];
static int8_t NRULES[3][CELLS];
static int inited = 0;

static int onb(int x, int y) { return x >= 0 && x < SIZE && y >= 0 && y < SIZE; }

static void add_rule(int me, int cut, int a, int b, int reply) {
    SaveRule *r = &RULES[me][cut][NRULES[me][cut]++];
    r->a = (int8_t)a;
    r->b = (int8_t)b;
    r->reply = (int8_t)reply;
}

static void init_tables(void) {
    if (inited) return;
    for (int c = 0; c < CELLS; c++) {
        int x = c / SIZE, y = c % SIZE, n = 0;
        for (int d = 0; d < 6; d++)
            if (onb(x + DX[d], y + DY[d])) NB[c][n++] = (int8_t)((x + DX[d]) * SIZE + y + DY[d]);
        NBN[c] = (int8_t)n;
    }
    for (int me = RED; me <= BLUE; me++) {
        for (int cut = 0; cut < CELLS; cut++) {
            int cx = cut / SIZE, cy = cut % SIZE;
            NRULES[me][cut] = 0;
            for (int d = 0; d < 6; d++) {
                int ax = cx + DX[d], ay = cy + DY[d];
                if (!onb(ax, ay)) continue;
                int a = ax * SIZE + ay;
                for (int k = 0; k < 6; k++) {
                    int bx = ax + BR[k][0], by = ay + BR[k][1];
                    int c1x = ax + BR[k][2], c1y = ay + BR[k][3];
                    int c2x = ax + BR[k][4], c2y = ay + BR[k][5];
                    if (!onb(bx, by)) continue;
                    int ox, oy;
                    if (c1x == cx && c1y == cy) { ox = c2x; oy = c2y; }
                    else if (c2x == cx && c2y == cy) { ox = c1x; oy = c1y; }
                    else continue;
                    if (!onb(ox, oy)) continue;
                    add_rule(me, cut, a, bx * SIZE + by, ox * SIZE + oy);
                }
                /* edge bridges (bridges.edge_carriers) */
                int p[2][4], np = 0;
                if (me == RED) {
                    if (ax == 1) { int q[4] = {0, ay, 0, ay + 1}; memcpy(p[np++], q, sizeof q); }
                    if (ax == SIZE - 2) { int q[4] = {SIZE - 1, ay, SIZE - 1, ay - 1}; memcpy(p[np++], q, sizeof q); }
                } else {
                    if (ay == 1) { int q[4] = {ax, 0, ax + 1, 0}; memcpy(p[np++], q, sizeof q); }
                    if (ay == SIZE - 2) { int q[4] = {ax, SIZE - 1, ax - 1, SIZE - 1}; memcpy(p[np++], q, sizeof q); }
                }
                for (int i = 0; i < np; i++) {
                    if (!onb(p[i][0], p[i][1]) || !onb(p[i][2], p[i][3])) continue;
                    int e1 = p[i][0] * SIZE + p[i][1], e2 = p[i][2] * SIZE + p[i][3];
                    if (e1 == cut) add_rule(me, cut, a, -1, e2);
                    else if (e2 == cut) add_rule(me, cut, a, -1, e1);
                }
            }
        }
    }
    inited = 1;
}

/* ------------------------------------------------------------ board code */

typedef struct {
    uint64_t s;
} Rng;

static inline uint64_t rnext(Rng *r) {
    uint64_t x = r->s;
    x ^= x >> 12;
    x ^= x << 25;
    x ^= x >> 27;
    r->s = x;
    return x * 2685821657736338717ULL;
}
static inline int rbelow(Rng *r, int n) { return (int)(((rnext(r) >> 32) * (uint64_t)n) >> 32); }

static inline int save_bridge(const int8_t *g, int me, int cut) {
    const SaveRule *r = RULES[me][cut];
    for (int i = 0, n = NRULES[me][cut]; i < n; i++)
        if (g[r[i].a] == me && (r[i].b < 0 || g[r[i].b] == me) && g[r[i].reply] == EMPTY)
            return r[i].reply;
    return -1;
}

static int red_wins(const int8_t *g) {
    uint8_t seen[CELLS];
    int st[CELLS], sp = 0;
    memset(seen, 0, sizeof seen);
    for (int y = 0; y < SIZE; y++)
        if (g[y] == RED) { seen[y] = 1; st[sp++] = y; }
    while (sp) {
        int c = st[--sp];
        if (c >= CELLS - SIZE) return 1;
        for (int k = 0; k < NBN[c]; k++) {
            int n = NB[c][k];
            if (!seen[n] && g[n] == RED) { seen[n] = 1; st[sp++] = n; }
        }
    }
    return 0;
}

/* Fill the board (in place). last = the move just played (-1 = none), so a
   bridge the tree's last move cut gets saved too. Returns 1 if Red wins. */
static int rollout(int8_t *g, int to_move, int bridge, int last, Rng *r) {
    int e[CELLS], n = 0;
    for (int i = 0; i < CELLS; i++)
        if (g[i] == EMPTY) e[n++] = i;
    for (int i = n - 1; i > 0; i--) {
        int j = rbelow(r, i + 1), t = e[i];
        e[i] = e[j];
        e[j] = t;
    }
    int colour = to_move;
    if (!bridge) {
        for (int i = 0; i < n; i++) { g[e[i]] = (int8_t)colour; colour = 3 - colour; }
        return red_wins(g);
    }
    int next = 0;
    for (;;) {
        int mv = last >= 0 ? save_bridge(g, colour, last) : -1;
        if (mv < 0) {
            while (next < n) {
                int c = e[next++];
                if (g[c] == EMPTY) { mv = c; break; }
            }
            if (mv < 0) break;
        }
        g[mv] = (int8_t)colour;
        last = mv;
        colour = 3 - colour;
    }
    return red_wins(g);
}

/* ------------------------------------------------------------------ MCTS */

typedef struct {
    int32_t child, sib; /* first child, next sibling (-1 = none) */
    int32_t visits;
    float wins; /* wins for mover */
    int32_t rn; /* RAVE playouts */
    float rw;   /* RAVE wins for mover */
    float prior; /* MoHex mode: normalised pattern prior */
    int8_t move, mover;
    int16_t nchild;
    int8_t netdone; /* children's priors already come from the network */
    float netv;     /* network's P(Red wins) at this node, if netdone */
} Node;

typedef struct {
    Node *pool;
    int used;
    int root;
    int8_t root_cells[CELLS];
    int root_to_move, root_empty;
    int valid, reused;
    Rng rng;
    int64_t iters;
} TState;

typedef struct {
    int to_move, flags, nthreads;
    const float *priors;
    float prior_weight, c, rave_k;
    double start, deadline;
} Params;

/* Stopping before the deadline (hc_set_stop). Thread 0 checks every
   STOP_EVERY iterations; when it decides to stop, all threads finish. */
static int ST_EARLY = 0;                  /* best move can no longer be caught */
static float ST_WIN = 2.0f, ST_LOSS = -1.0f; /* game decided: stop if win rate >= / <= */
static double ST_MIN_FRAC = 0.1;          /* never before this fraction of the budget */
static int64_t ST_MIN_VISITS = 2000;      /* best move needs this many visits first */
#define STOP_EVERY 1024
static volatile int stop_now = 0;
static int stopped_early = 0;

/* MoHex-mode tuning (hc_set_mohex). Defaults: Benzene MoHexSearch.cpp. */
static float MX_RAVE_INIT = 2.12f, MX_RAVE_FINAL = 830.0f, MX_FPU = 0.35f;
static float MX_PB = 2.47f;
static int MX_EXPAND = 10;

/* Pattern weights: [local][key], key = canonical 6-neighbour pattern. */
#define NPAT 15625 /* 5^6 */
static float GAMMA[2][NPAT];
static int gamma_ready = 0;

static TState TS[MAXT];
static uint64_t seed_base = 0;

static double now(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}

static int new_node(TState *t, int move, int mover) {
    if (t->used >= POOL_CAP) return -1;
    Node *n = &t->pool[t->used];
    n->child = n->sib = -1;
    n->visits = 0;
    n->wins = 0;
    n->rn = 0;
    n->rw = 0;
    n->move = (int8_t)move;
    n->mover = (int8_t)mover;
    n->nchild = 0;
    n->prior = 0;
    n->netdone = 0;
    n->netv = 0.5f;
    return t->used++;
}

static int find_child(TState *t, int node, int move) {
    for (int c = t->pool[node].child; c >= 0; c = t->pool[c].sib)
        if (t->pool[c].move == move) return c;
    return -1;
}

static void iterate(TState *t, const Params *p) {
    Node *P = t->pool;
    int8_t g[CELLS];
    memcpy(g, t->root_cells, CELLS);
    int path[CELLS + 2], depth = 0;
    int node = t->root, colour = t->root_to_move, nempty = t->root_empty, last = -1;
    path[depth++] = node;
    int rave = p->flags & F_RAVE;

    /* 1. SELECT while fully expanded */
    while (nempty > 0 && P[node].nchild >= nempty) {
        Node *nd = &P[node];
        double lnN = log((double)nd->visits);
        int best = -1;
        double bv = -1e300;
        int at_root = (node == t->root) && p->priors;
        for (int c = nd->child; c >= 0; c = P[c].sib) {
            const Node *ch = &P[c];
            double n = ch->visits, q = ch->wins / n, v;
            if (rave && ch->rn > 0) {
                double beta = sqrt(p->rave_k / (3.0 * n + p->rave_k));
                v = (1 - beta) * q + beta * (ch->rw / ch->rn);
            } else v = q;
            v += p->c * sqrt(lnN / n);
            if (at_root) v += p->prior_weight * p->priors[ch->move] / (n + 1);
            if (v > bv) { bv = v; best = c; }
        }
        node = best;
        g[P[node].move] = P[node].mover;
        last = P[node].move;
        colour = 3 - colour;
        nempty--;
        path[depth++] = node;
    }

    /* 2. EXPAND one untried move */
    if (nempty > 0 && P[node].nchild < nempty) {
        uint8_t used[CELLS];
        memset(used, 0, sizeof used);
        for (int c = P[node].child; c >= 0; c = P[c].sib) used[P[c].move] = 1;
        int cand[CELLS], nc = 0, mv;
        for (int i = 0; i < CELLS; i++)
            if (g[i] == EMPTY && !used[i]) cand[nc++] = i;
        if (node == t->root && p->priors) { /* best prior first */
            mv = cand[0];
            for (int i = 1; i < nc; i++)
                if (p->priors[cand[i]] > p->priors[mv]) mv = cand[i];
        } else mv = cand[rbelow(&t->rng, nc)];
        int ch = new_node(t, mv, colour);
        if (ch >= 0) {
            P[ch].sib = P[node].child;
            P[node].child = ch;
            P[node].nchild++;
            node = ch;
            path[depth++] = ch;
            g[mv] = (int8_t)colour;
            last = mv;
            colour = 3 - colour;
        }
    }

    /* 3. SIMULATE (g becomes the final board) */
    int winner = rollout(g, colour, p->flags & F_BRIDGE, last, &t->rng) ? RED : BLUE;

    /* 4. BACKPROPAGATE (+ AMAF: a child counts if its move ended up its mover's) */
    for (int i = 0; i < depth; i++) {
        Node *nd = &P[path[i]];
        nd->visits++;
        if (nd->mover == winner) nd->wins += 1;
        if (rave)
            for (int c = nd->child; c >= 0; c = P[c].sib)
                if (g[P[c].move] == P[c].mover) {
                    P[c].rn++;
                    if (P[c].mover == winner) P[c].rw += 1;
                }
    }
    t->iters++;
}

/* --------------------------------------------------------- neural network */
/* Forward pass of search/netref.py's HexNet (BatchNorm folded in by
   search/export_net.py). Weights are read-only and shared by all threads;
   each call uses its own stack buffers. */

#define NET_MAXF 128
typedef struct {
    int blocks, f, vh;
    float *stem_w, *stem_b;
    float **cw, **cb; /* 2 * blocks convs */
    float *pw, *pb, *pfw, *pfb, *vw, *vb, *v1w, *v1b, *v2w, *v2b;
} Net;
static Net NET;
static int net_ready = 0;
static int MX_NET_THRESHOLD = 64; /* node visits before its priors come from the net */
static float MX_NET_VALUE = 0.0f;  /* weight of the network's value vs the rollout (0 = rollouts only) */

/* Activations use a zero-bordered 13x13 layout (PS = 169 floats per channel),
   so every 3x3 tap is one contiguous shifted multiply-add over the board
   that the compiler vectorises (AVX2/FMA with -march=x86-64-v3). */
#define PW 13
#define PS (PW * PW)
#define PIN(i) (((i) / SIZE + 1) * PW + (i) % SIZE + 1) /* cell -> padded index */
static int border_mask_ready = 0;
static float BORDER[PS]; /* 1 inside the board, 0 on the border */

static void conv3(const float *in, int C, float *out, int Fo, const float *w, const float *b,
                  const float *res) {
    const int lo = PW + 1, hi = PS - PW - 1; /* first/last interior index range */
    for (int f = 0; f < Fo; f++) {
        float acc[PS];
        for (int p = 0; p < PS; p++) acc[p] = b[f];
        for (int c = 0; c < C; c++) {
            const float *ic = in + c * PS, *wk = w + (f * C + c) * 9;
            for (int ky = -1; ky <= 1; ky++)
                for (int kx = -1; kx <= 1; kx++) {
                    const float k = wk[(ky + 1) * 3 + (kx + 1)];
                    const float *src = ic + ky * PW + kx;
                    for (int p = lo; p < hi; p++) acc[p] += k * src[p];
                }
        }
        float *o = out + f * PS;
        if (res) {
            const float *r = res + f * PS;
            for (int p = 0; p < PS; p++) { float v = acc[p] + r[p]; o[p] = (v > 0 ? v : 0) * BORDER[p]; }
        } else
            for (int p = 0; p < PS; p++) o[p] = (acc[p] > 0 ? acc[p] : 0) * BORDER[p];
    }
}

/* Policy logits (indexed by board cell) and value for the side to move. */
static void net_forward(const int8_t *g, int me, float *logits, float *value) {
    int F = NET.f;
    if (!border_mask_ready) {
        for (int p = 0; p < PS; p++) BORDER[p] = 0;
        for (int i = 0; i < CELLS; i++) BORDER[PIN(i)] = 1;
        border_mask_ready = 1;
    }
    float in[3 * PS], A[NET_MAXF * PS], B[NET_MAXF * PS], T[NET_MAXF * PS];
    memset(in, 0, sizeof in);
    for (int i = 0; i < CELLS; i++) {
        int x = i / SIZE, y = i % SIZE;
        int q = PIN(me == RED ? i : y * SIZE + x); /* canonical (Blue: transposed) */
        in[q] = g[i] == me;
        in[PS + q] = g[i] == 3 - me;
        in[2 * PS + q] = 1.0f;
    }
    conv3(in, 3, A, F, NET.stem_w, NET.stem_b, NULL);
    for (int k = 0; k < NET.blocks; k++) {
        conv3(A, F, T, F, NET.cw[2 * k], NET.cb[2 * k], NULL);
        conv3(T, F, B, F, NET.cw[2 * k + 1], NET.cb[2 * k + 1], A);
        memcpy(A, B, sizeof(float) * F * PS);
    }
    float h[2 * CELLS];
    for (int c = 0; c < 2; c++)
        for (int i = 0; i < CELLS; i++) {
            float v = NET.pb[c];
            for (int f = 0; f < F; f++) v += NET.pw[c * F + f] * A[f * PS + PIN(i)];
            h[c * CELLS + i] = v > 0 ? v : 0;
        }
    for (int o = 0; o < CELLS; o++) {
        float v = NET.pfb[o];
        const float *w = NET.pfw + o * 2 * CELLS;
        for (int k = 0; k < 2 * CELLS; k++) v += w[k] * h[k];
        int x = o / SIZE, y = o % SIZE;
        logits[me == RED ? o : y * SIZE + x] = v; /* back to board cells */
    }
    if (value) {
        float vh[CELLS], hid[NET_MAXF * 4];
        for (int i = 0; i < CELLS; i++) {
            float v = NET.vb[0];
            for (int f = 0; f < F; f++) v += NET.vw[f] * A[f * PS + PIN(i)];
            vh[i] = v > 0 ? v : 0;
        }
        for (int j = 0; j < NET.vh; j++) {
            float v = NET.v1b[j];
            for (int p = 0; p < CELLS; p++) v += NET.v1w[j * CELLS + p] * vh[p];
            hid[j] = v > 0 ? v : 0;
        }
        float v = NET.v2b[0];
        for (int j = 0; j < NET.vh; j++) v += NET.v2w[j] * hid[j];
        *value = tanhf(v);
    }
}

/* Replace the children's priors of `node` by the network's policy. */
static void net_priors(TState *t, int node, const int8_t *g, int colour) {
    float logits[CELLS], mx = -1e30f, sum = 0, v;
    Node *P = t->pool;
    net_forward(g, colour, logits, &v);
    /* value is for the side to move (colour); store P(Red wins) */
    P[node].netv = colour == RED ? 0.5f * (v + 1.0f) : 0.5f * (1.0f - v);
    for (int c = P[node].child; c >= 0; c = P[c].sib)
        if (logits[P[c].move] > mx) mx = logits[P[c].move];
    for (int c = P[node].child; c >= 0; c = P[c].sib) {
        P[c].prior = expf(logits[P[c].move] - mx);
        sum += P[c].prior;
    }
    for (int c = P[node].child; c >= 0; c = P[c].sib) P[c].prior /= sum;
    P[node].netdone = 1;
}

/* ------------------------------------------------------- patterns (#38) */

/* Key of the 6 neighbours of cell c, seen by `me` (the player about to
   move): 0 empty, 1 mine, 2 theirs, 3 my edge, 4 their edge. Blue reads the
   board transposed so both colours share one table, and a pattern and its
   180-degree rotation share a key. Must match bench/patterns.py. */
static int pattern_key(const int8_t *g, int c, int me) {
    int x = c / SIZE, y = c % SIZE, v[6];
    for (int k = 0; k < 6; k++) {
        int d = me == RED ? k : 5 - k;
        int nx = x + DX[d], ny = y + DY[d];
        if (onb(nx, ny)) {
            int s = g[nx * SIZE + ny];
            v[k] = s == EMPTY ? 0 : (s == me ? 1 : 2);
        } else {
            int my_axis_out = me == RED ? (nx < 0 || nx >= SIZE) : (ny < 0 || ny >= SIZE);
            v[k] = my_axis_out ? 3 : 4;
        }
    }
    int a = 0, b = 0;
    for (int k = 0; k < 6; k++) {
        a = a * 5 + v[k];
        b = b * 5 + v[(k + 3) % 6];
    }
    return a < b ? a : b;
}

static int adjacent(int a, int b) {
    if (b < 0) return 0;
    for (int k = 0; k < NBN[a]; k++)
        if (NB[a][k] == b) return 1;
    return 0;
}

static void init_isqrt(void);

static void ensure_gamma(void) {
    if (gamma_ready) return;
    init_isqrt();
    for (int l = 0; l < 2; l++)
        for (int i = 0; i < NPAT; i++) GAMMA[l][i] = 1.0f;
    gamma_ready = 1;
}

#define ISQRT_N 65536
static float INV_SQRT[ISQRT_N]; /* INV_SQRT[k] = 1 / sqrt(k) */

static void init_isqrt(void) {
    INV_SQRT[0] = 1.0f;
    for (int k = 1; k < ISQRT_N; k++) INV_SQRT[k] = (float)(1.0 / sqrt((double)k));
}

/* Hot path: float math, table 1/sqrt, no log unless the UCB term is on. */
static inline float mohex_value(const Node *ch, float lnN, const Params *p, float p1, float p2) {
    int32_t n = ch->visits;
    float v;
    if (n > 0) {
        float inv_n = 1.0f / (float)n;
        float mv = ch->wins * inv_n;
        if (p->c > 0) mv += p->c * sqrtf(lnN * inv_n);
        if (ch->rn > 0) {
            float r = (float)ch->rn;
            float w = r / ((float)n * (p1 + p2 * r) + r);
            v = w * (ch->rw / r) + (1.0f - w) * mv;
        } else v = mv;
    } else if (ch->rn > 0) v = ch->rw / (float)ch->rn;
    else v = MX_FPU;
    int k = n + 1;
    return v + MX_PB * ch->prior * (k < ISQRT_N ? INV_SQRT[k] : 1.0f / sqrtf((float)k));
}

/* Create every child of `node` at once; returns 0 if the pool is full. */
static int expand_all(TState *t, int node, const int8_t *g, int colour, int last, const Params *p) {
    int cells[CELLS], n = 0;
    float gam[CELLS], sum = 0;
    for (int i = 0; i < CELLS; i++)
        if (g[i] == EMPTY) {
            float v = GAMMA[adjacent(i, last)][pattern_key(g, i, colour)];
            if (node == t->root && p->priors) v *= 1e-3f + p->priors[i]; /* CNN hook (#35) */
            cells[n] = i;
            gam[n] = v;
            sum += v;
            n++;
        }
    if (t->used + n > POOL_CAP) return 0;
    Node *P = t->pool;
    for (int i = 0; i < n; i++) {
        int ch = new_node(t, cells[i], colour);
        P[ch].rn = 8;      /* MoHex: RAVE 0.5 over 8 virtual games */
        P[ch].rw = 4;
        P[ch].prior = sum > 0 ? gam[i] / sum : 1.0f / n;
        P[ch].sib = P[node].child;
        P[node].child = ch;
    }
    P[node].nchild = (int16_t)n;
    return 1;
}

static void iterate_mohex(TState *t, const Params *p) {
    Node *P = t->pool;
    int8_t g[CELLS];
    memcpy(g, t->root_cells, CELLS);
    int path[CELLS + 2], depth = 0;
    int node = t->root, colour = t->root_to_move, nempty = t->root_empty, last = -1;
    path[depth++] = node;

    for (;;) {
        if (nempty == 0) break;
        if (P[node].nchild == 0) {
            if (node != t->root && P[node].visits < MX_EXPAND) break;
            if (!expand_all(t, node, g, colour, last, p)) break;
        }
        if ((p->flags & F_NET) && net_ready && !P[node].netdone &&
            (node == t->root || P[node].visits >= MX_NET_THRESHOLD))
            net_priors(t, node, g, colour);
        float lnN = p->c > 0 ? logf((float)P[node].visits + 1) : 0.0f;
        float p1 = 1.0f / MX_RAVE_INIT, p2 = 1.0f / MX_RAVE_FINAL;
        int best = -1;
        float bv = -1e30f;
        for (int c = P[node].child; c >= 0; c = P[c].sib) {
            float v = mohex_value(&P[c], lnN, p, p1, p2);
            if (v > bv) { bv = v; best = c; }
        }
        node = best;
        g[P[node].move] = P[node].mover;
        last = P[node].move;
        colour = 3 - colour;
        nempty--;
        path[depth++] = node;
    }

    int winner = rollout(g, colour, p->flags & F_BRIDGE, last, &t->rng) ? RED : BLUE;

    /* Result to back up, as P(Red wins). With the value head on, blend the
       rollout with the network's value of the deepest evaluated node on the
       path (MoHex-3HNN-style mixing; RAVE stays rollout-only). */
    float z = winner == RED ? 1.0f : 0.0f;
    if ((p->flags & F_NET) && MX_NET_VALUE > 0)
        for (int i = depth - 1; i >= 0; i--)
            if (P[path[i]].netdone) {
                z = (1.0f - MX_NET_VALUE) * z + MX_NET_VALUE * P[path[i]].netv;
                break;
            }

    for (int i = 0; i < depth; i++) {
        Node *nd = &P[path[i]];
        nd->visits++;
        if (nd->mover) nd->wins += nd->mover == RED ? z : 1.0f - z;
        for (int c = nd->child; c >= 0; c = P[c].sib)
            if (g[P[c].move] == P[c].mover) {
                P[c].rn++;
                if (P[c].mover == winner) P[c].rw += 1;
            }
    }
    t->iters++;
}

static int should_stop(const Params *p);

static void *worker(void *arg) {
    void **a = (void **)arg;
    TState *t = (TState *)a[0];
    const Params *p = (const Params *)a[1];
    int it = 0, mohex = p->flags & F_MOHEX, first = t == &TS[0];
    while (t->root_empty > 0 && (it == 0 || (!stop_now && now() < p->deadline) || t->pool[t->root].nchild == 0)) {
        if (mohex) iterate_mohex(t, p);
        else iterate(t, p);
        it++;
        if (first && it % STOP_EVERY == 0 && should_stop(p)) stop_now = 1;
    }
    return NULL;
}

static void run_threads(const Params *p) {
    pthread_t th[MAXT];
    void *args[MAXT][2] = {{0}};
    int started[MAXT] = {0};
    stop_now = 0;
    for (int i = 0; i < p->nthreads; i++) { args[i][0] = &TS[i]; args[i][1] = (void *)p; }
    for (int i = 1; i < p->nthreads; i++)
        started[i] = pthread_create(&th[i], NULL, worker, args[i]) == 0;
    worker(args[0]);
    for (int i = 1; i < p->nthreads; i++) {
        if (started[i]) pthread_join(th[i], NULL);
        else worker(args[i]); /* thread could not start: run its share here */
    }
}

static int last_mode = -1;
void hc_reset(void);

static void prepare(TState *t, int idx, const int8_t *cells, int to_move, int reuse) {
    if (!t->pool) t->pool = (Node *)malloc(sizeof(Node) * (size_t)POOL_CAP);
    if (!t->rng.s) t->rng.s = (seed_base ? seed_base : (uint64_t)(now() * 1e9)) * 0x9E3779B97F4A7C15ULL + (uint64_t)idx * 7919 + 1;
    t->iters = 0;
    t->reused = 0;
    int empty = 0;
    for (int i = 0; i < CELLS; i++) empty += cells[i] == EMPTY;
    if (reuse && t->valid && to_move == t->root_to_move) {
        int added[2], na = 0, bad = 0;
        for (int i = 0; i < CELLS && !bad; i++)
            if (t->root_cells[i] != cells[i]) {
                if (t->root_cells[i] != EMPTY || na >= 2) bad = 1;
                else added[na++] = i;
            }
        if (!bad && na == 0) { t->reused = 1; return; }
        if (!bad && na == 2 && t->used < POOL_CAP / 2) {
            int m1 = cells[added[0]] == to_move ? added[0] : added[1];
            int m2 = m1 == added[0] ? added[1] : added[0];
            if (cells[m1] == to_move && cells[m2] == 3 - to_move) {
                int c1 = find_child(t, t->root, m1);
                int c2 = c1 >= 0 ? find_child(t, c1, m2) : -1;
                if (c2 >= 0) {
                    t->root = c2;
                    memcpy(t->root_cells, cells, CELLS);
                    t->root_empty = empty;
                    t->reused = 1;
                    return;
                }
            }
        }
    }
    t->used = 0;
    t->root = new_node(t, -1, 0);
    memcpy(t->root_cells, cells, CELLS);
    t->root_to_move = to_move;
    t->root_empty = empty;
    t->valid = 1;
}

static void merge(int nthreads, double *visits, double *wins) {
    for (int i = 0; i < CELLS; i++) visits[i] = wins[i] = 0;
    for (int i = 0; i < nthreads; i++) {
        TState *t = &TS[i];
        for (int c = t->pool[t->root].child; c >= 0; c = t->pool[c].sib) {
            visits[t->pool[c].move] += t->pool[c].visits;
            wins[t->pool[c].move] += t->pool[c].wins;
        }
    }
}

static int most_visited(const double *visits) {
    int best = -1;
    for (int i = 0; i < CELLS; i++)
        if (visits[i] > 0 && (best < 0 || visits[i] > visits[best])) best = i;
    return best;
}

/* Called by thread 0 while the others are still searching, so the counts it
   reads can be a few iterations stale; that only makes it stop a little later. */
static int should_stop(const Params *p) {
    if (!ST_EARLY && ST_WIN > 1.0f && ST_LOSS < 0.0f) return 0;
    double t = now(), used = t - p->start, total = p->deadline - p->start;
    if (total <= 0 || used < ST_MIN_FRAC * total) return 0;
    double visits[CELLS], wins[CELLS];
    merge(p->nthreads, visits, wins);
    int best = most_visited(visits);
    if (best < 0 || visits[best] < ST_MIN_VISITS) return 0;
    double second = 0;
    for (int i = 0; i < CELLS; i++)
        if (i != best && visits[i] > second) second = visits[i];
    int64_t it = 0;
    for (int i = 0; i < p->nthreads; i++) it += TS[i].iters;
    double left = used > 0 ? it / used * (p->deadline - t) : 0;
    if (ST_EARLY && visits[best] - second > left) return 1;     /* can't be caught */
    double rate = wins[best] / visits[best];
    if (rate >= ST_WIN || rate <= ST_LOSS) return 1;            /* game decided */
    return 0;
}

/* -------------------------------------------------------------- the API */

/*
 * Returns the chosen cell (or -1 if the board is full).
 * out_visits[121]: summed root visit counts. out_stats[6]: iterations,
 * nodes in thread 0's tree, extended (0/1), threads that reused a tree,
 * win rate of the chosen move for to_move (x 1e6), its visits.
 */
int hc_search(const int8_t *cells, int to_move, double budget_sec, int nthreads, int flags,
              const float *priors, float prior_weight, float c, float rave_k, double extend_frac,
              int32_t *out_visits, int64_t *out_stats) {
    init_tables();
    ensure_gamma();
    if (nthreads < 1) nthreads = 1;
    if (nthreads > MAXT) nthreads = MAXT;
    if ((flags & F_MOHEX) != last_mode) { /* trees of the other mode are not reusable */
        for (int i = 0; i < MAXT; i++) TS[i].valid = 0;
        last_mode = flags & F_MOHEX;
    }
    for (int i = 0; i < nthreads; i++) prepare(&TS[i], i, cells, to_move, flags & F_REUSE);
    for (int i = nthreads; i < MAXT; i++) TS[i].valid = 0; /* fewer threads now: drop stale trees */
    if (TS[0].root_empty == 0) return -1;

    Params p;
    p.to_move = to_move;
    p.flags = flags;
    p.nthreads = nthreads;
    p.priors = priors;
    p.prior_weight = prior_weight;
    p.c = c;
    p.rave_k = rave_k;
    p.start = now();
    p.deadline = p.start + budget_sec;
    run_threads(&p);
    stopped_early = stop_now;

    double visits[CELLS], wins[CELLS];
    merge(nthreads, visits, wins);
    int best = most_visited(visits), extended = 0;

    if ((flags & F_EXTEND) && extend_frac > 0) {
        double maxv = visits[best], bestrate = -1;
        int byrate = best;
        for (int i = 0; i < CELLS; i++)
            if (visits[i] >= 0.1 * maxv && visits[i] > 0 && wins[i] / visits[i] > bestrate) {
                bestrate = wins[i] / visits[i];
                byrate = i;
            }
        if (byrate != best) {
            p.start = now();
            p.deadline = p.start + budget_sec * extend_frac;
            run_threads(&p);
            stopped_early = stopped_early && stop_now;
            merge(nthreads, visits, wins);
            best = most_visited(visits);
            extended = 1;
        }
    }

    if (out_visits)
        for (int i = 0; i < CELLS; i++) out_visits[i] = (int32_t)visits[i];
    if (out_stats) {
        int64_t it = 0, reused = 0;
        for (int i = 0; i < nthreads; i++) { it += TS[i].iters; reused += TS[i].reused; }
        out_stats[0] = it;
        out_stats[1] = TS[0].used;
        out_stats[2] = extended;
        out_stats[3] = reused;
        out_stats[4] = best >= 0 && visits[best] > 0 ? (int64_t)(1e6 * wins[best] / visits[best]) : -1;
        out_stats[5] = best >= 0 ? (int64_t)visits[best] : 0;
    }
    return best;
}

/* Stopping before the deadline. early: stop once the most-visited root move
   can't be overtaken in the time left. win/loss: stop once the chosen move's
   win rate is >= win or <= loss (use win > 1, loss < 0 to turn this off).
   Neither happens before min_frac of the budget or min_visits on the best move. */
void hc_set_stop(int early, float win, float loss, double min_frac, int min_visits) {
    ST_EARLY = early;
    ST_WIN = win;
    ST_LOSS = loss;
    ST_MIN_FRAC = min_frac;
    ST_MIN_VISITS = min_visits;
}

int hc_stopped_early(void) { return stopped_early; }

/* MoHex-mode parameters (negative = keep the current value). */
void hc_set_mohex(float rave_init, float rave_final, float fpu, float pb, int expand) {
    if (rave_init > 0) MX_RAVE_INIT = rave_init;
    if (rave_final > 0) MX_RAVE_FINAL = rave_final;
    if (fpu >= 0) MX_FPU = fpu;
    if (pb >= 0) MX_PB = pb;
    if (expand >= 0) MX_EXPAND = expand;
}

/* Load pattern weights: n = 2 * 15625 floats, [local][key]. n = 0 resets to 1. */
void hc_set_patterns(const float *gamma, int n) {
    gamma_ready = 0;
    ensure_gamma();
    if (gamma && n == 2 * NPAT)
        for (int l = 0; l < 2; l++)
            for (int i = 0; i < NPAT; i++) GAMMA[l][i] = gamma[l * NPAT + i] > 0 ? gamma[l * NPAT + i] : 1e-6f;
    hc_reset();
}

/* Load search/export_net.py output. Returns 1 on success, 0 on failure. */
int hc_load_net(const char *path, int threshold) {
    FILE *f = fopen(path, "rb");
    if (!f) return 0;
    char magic[4];
    int hdr[3];
    if (fread(magic, 1, 4, f) != 4 || memcmp(magic, "HXN1", 4) || fread(hdr, sizeof(int), 3, f) != 3 ||
        hdr[1] > NET_MAXF || hdr[2] > NET_MAXF * 4 || hdr[0] < 0 || hdr[0] > 64) {
        fclose(f);
        return 0;
    }
    int B = hdr[0], F = hdr[1], H = hdr[2], ok = 1;
#define RD(ptr, n) do { ptr = (float *)malloc(sizeof(float) * (n)); if (!ptr || fread(ptr, sizeof(float), (n), f) != (size_t)(n)) ok = 0; } while (0)
    Net n;
    n.blocks = B; n.f = F; n.vh = H;
    RD(n.stem_w, F * 3 * 9); RD(n.stem_b, F);
    n.cw = (float **)malloc(sizeof(float *) * 2 * (B ? B : 1));
    n.cb = (float **)malloc(sizeof(float *) * 2 * (B ? B : 1));
    for (int k = 0; k < 2 * B && ok; k++) { RD(n.cw[k], F * F * 9); RD(n.cb[k], F); }
    RD(n.pw, 2 * F); RD(n.pb, 2); RD(n.pfw, CELLS * 2 * CELLS); RD(n.pfb, CELLS);
    RD(n.vw, F); RD(n.vb, 1); RD(n.v1w, H * CELLS); RD(n.v1b, H); RD(n.v2w, H); RD(n.v2b, 1);
#undef RD
    fclose(f);
    if (!ok) return 0;
    init_tables();
    NET = n;
    net_ready = 1;
    if (threshold > 0) MX_NET_THRESHOLD = threshold;
    hc_reset();
    return 1;
}

/* Network output for tests: logits[121] by board cell, value for to_move. */
/* Weight of the network value in backed-up results (0..1). */
void hc_set_net_value(float weight) {
    MX_NET_VALUE = weight < 0 ? 0 : (weight > 1 ? 1 : weight);
}

int hc_net_eval(const int8_t *cells, int to_move, float *logits, float *value) {
    if (!net_ready) return 0;
    net_forward(cells, to_move, logits, value);
    return 1;
}

int hc_pattern_key(const int8_t *cells, int cell, int me) {
    init_tables();
    return pattern_key(cells, cell, me);
}

/* Forget all trees (e.g. a new game in the same process). */
void hc_reset(void) {
    for (int i = 0; i < MAXT; i++) TS[i].valid = 0;
}

/* Fix the RNG seeds (tests). Takes effect for threads not yet seeded. */
void hc_seed(uint64_t seed) {
    seed_base = seed;
    for (int i = 0; i < MAXT; i++) TS[i].rng.s = 0;
}

/* --- small entry points so tests can check C against the Python code --- */
int hc_red_wins(const int8_t *cells) {
    init_tables();
    return red_wins(cells);
}

int hc_bridge_reply(const int8_t *cells, int me, int cut) {
    init_tables();
    return save_bridge(cells, me, cut);
}

/* Random playout on a copy. Returns 1 if Red wins. */
int hc_rollout(const int8_t *cells, int to_move, int bridge, int last) {
    static Rng r = {88172645463325252ULL};
    init_tables();
    int8_t g[CELLS];
    memcpy(g, cells, CELLS);
    return rollout(g, to_move, bridge, last, &r);
}

/* Rollouts per second on one thread, for bench/speed.py. */
double hc_rollout_rate(const int8_t *cells, int to_move, int bridge, double seconds) {
    init_tables();
    Rng r = {0x2545F4914F6CDD1DULL};
    int8_t g[CELLS];
    long n = 0;
    double end = now() + seconds, start = now();
    while (now() < end)
        for (int k = 0; k < 64; k++, n++) {
            memcpy(g, cells, CELLS);
            rollout(g, to_move, bridge, -1, &r);
        }
    return n / (now() - start);
}
