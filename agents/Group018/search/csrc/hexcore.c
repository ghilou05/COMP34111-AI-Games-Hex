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
 * Build: see agents/Group018/build.sh. Valid C99 and C++.
 */
#include <math.h>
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
#define POOL_CAP (1 << 22) /* nodes per thread (virtual memory; only touched pages count) */

#define F_BRIDGE 1
#define F_RAVE 2
#define F_EXTEND 4
#define F_REUSE 8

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
    int8_t move, mover;
    int16_t nchild;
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
    double deadline;
} Params;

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

static void *worker(void *arg) {
    void **a = (void **)arg;
    TState *t = (TState *)a[0];
    const Params *p = (const Params *)a[1];
    int it = 0;
    while (t->root_empty > 0 && (it == 0 || now() < p->deadline || t->pool[t->root].nchild == 0)) {
        iterate(t, p);
        it++;
    }
    return NULL;
}

static void run_threads(const Params *p) {
    pthread_t th[MAXT];
    void *args[MAXT][2] = {{0}};
    int started[MAXT] = {0};
    for (int i = 0; i < p->nthreads; i++) { args[i][0] = &TS[i]; args[i][1] = (void *)p; }
    for (int i = 1; i < p->nthreads; i++)
        started[i] = pthread_create(&th[i], NULL, worker, args[i]) == 0;
    worker(args[0]);
    for (int i = 1; i < p->nthreads; i++) {
        if (started[i]) pthread_join(th[i], NULL);
        else worker(args[i]); /* thread could not start: run its share here */
    }
}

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

/* -------------------------------------------------------------- the API */

/*
 * Returns the chosen cell (or -1 if the board is full).
 * out_visits[121]: summed root visit counts. out_stats[4]: iterations,
 * nodes in thread 0's tree, extended (0/1), threads that reused a tree.
 */
int hc_search(const int8_t *cells, int to_move, double budget_sec, int nthreads, int flags,
              const float *priors, float prior_weight, float c, float rave_k, double extend_frac,
              int32_t *out_visits, int64_t *out_stats) {
    init_tables();
    if (nthreads < 1) nthreads = 1;
    if (nthreads > MAXT) nthreads = MAXT;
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
    p.deadline = now() + budget_sec;
    run_threads(&p);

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
            p.deadline = now() + budget_sec * extend_frac;
            run_threads(&p);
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
    }
    return best;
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
