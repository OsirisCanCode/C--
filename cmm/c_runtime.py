"""Embedded C99 runtime for the C-- C backend.

The runtime is a library of small C snippets.  Each snippet starts with a
``//@ name`` header (optionally ``//@ name provides A B C`` when it defines
more than one identifier).  The code generator records which snippets the
generated program calls; :func:`render_runtime` then emits exactly those
snippets plus everything they depend on, in library order.  Dependencies
are found automatically by scanning each snippet for identifiers provided by
other snippets.  Emitting only what is used keeps the generated C free of
"unused function" warnings under ``-Wall -Wextra``.

Value model (mirrors the interpreter's value semantics):

* ``int``/``float``/``bool`` are plain C scalars.
* Strings, collections and structs are reference-counted heap objects that
  are shared on copy and cloned on first mutation (copy-on-write), which is
  observably identical to the interpreter's deep copies.
* Collection elements and struct fields are stored as ``CmmVal`` unions,
  interpreted through a ``CmmType`` descriptor.
* Every runtime error goes through ``cmm_fail``, which renders exactly the
  same diagnostic (header, source snippet, "what went wrong", "how to fix",
  example) as the interpreter, including Python's ``textwrap`` line breaks.
"""

from __future__ import annotations

import functools
import re

RUNTIME_SOURCE = r"""
//@ cmm_core provides CMM_IMMORTAL CMM_MAX_SIZE CMM_K_INT CMM_K_FLOAT CMM_K_BOOL CMM_K_STRING CMM_K_ARRAY CMM_K_LIST CMM_K_STACK CMM_K_QUEUE CMM_K_SET CMM_K_MAP CMM_K_STRUCT CmmType CmmVal CmmHdr CmmStr CmmSeq CmmEnt CmmMap CmmRec CmmBuf
#define CMM_IMMORTAL ((int64_t)1 << 60)
#define CMM_MAX_SIZE 10000000
enum {
    CMM_K_INT, CMM_K_FLOAT, CMM_K_BOOL, CMM_K_STRING,
    CMM_K_ARRAY, CMM_K_LIST, CMM_K_STACK, CMM_K_QUEUE,
    CMM_K_SET, CMM_K_MAP, CMM_K_STRUCT
};
typedef struct CmmType CmmType;
struct CmmType {
    int kind;
    const CmmType *elem;            /* element type; value type for maps */
    const CmmType *key;             /* key type for maps and sets */
    const char *name;               /* struct name */
    int nfields;
    const char *const *fnames;
    const CmmType *const *ftypes;
};
typedef union { int64_t i; double f; bool b; void *p; } CmmVal;
typedef struct { int64_t rc; const CmmType *t; } CmmHdr;
typedef struct { CmmHdr h; int64_t len; int64_t nchars; const char *s; } CmmStr;
typedef struct { CmmHdr h; int64_t len; int64_t cap; int64_t head; CmmVal *a; } CmmSeq;
typedef struct { CmmVal k; CmmVal v; uint64_t hash; bool live; } CmmEnt;
typedef struct { CmmHdr h; int64_t len; int64_t n; int64_t cap; int64_t icap; CmmEnt *e; int64_t *idx; } CmmMap;
typedef struct { CmmHdr h; CmmVal *f; } CmmRec;
typedef struct { char *p; int64_t len; int64_t cap; } CmmBuf;

//@ cmm_oom
static void cmm_oom(void) {
    fflush(stdout);
    fputs("fatal error: out of memory\n", stderr);
    exit(3);
}

//@ cmm_alloc
static void *cmm_alloc(size_t n) {
    void *p = malloc(n ? n : 1);
    if (!p) cmm_oom();
    return p;
}

//@ cmm_grow
static void *cmm_grow(void *p, size_t n) {
    void *q = realloc(p, n ? n : 1);
    if (!q) cmm_oom();
    return q;
}

//@ cmm_vi
static CmmVal cmm_vi(int64_t x) { CmmVal v; v.i = x; return v; }

//@ cmm_vf
static CmmVal cmm_vf(double x) { CmmVal v; v.f = x; return v; }

//@ cmm_vb
static CmmVal cmm_vb(bool x) { CmmVal v; v.i = 0; v.b = x; return v; }

//@ cmm_vp
static CmmVal cmm_vp(void *x) { CmmVal v; v.p = x; return v; }

//@ cmm_t_int
static const CmmType cmm_t_int = {CMM_K_INT, NULL, NULL, NULL, 0, NULL, NULL};

//@ cmm_t_float
static const CmmType cmm_t_float = {CMM_K_FLOAT, NULL, NULL, NULL, 0, NULL, NULL};

//@ cmm_t_bool
static const CmmType cmm_t_bool = {CMM_K_BOOL, NULL, NULL, NULL, 0, NULL, NULL};

//@ cmm_t_string
static const CmmType cmm_t_string = {CMM_K_STRING, NULL, NULL, NULL, 0, NULL, NULL};

//@ cmm_is_heap
static bool cmm_is_heap(const CmmType *t) { return t->kind >= CMM_K_STRING; }

//@ cmm_retain
static void *cmm_retain(void *o) {
    ((CmmHdr *)o)->rc++;
    return o;
}

//@ cmm_val_retain
static CmmVal cmm_val_retain(CmmVal v, const CmmType *t) {
    if (cmm_is_heap(t)) cmm_retain(v.p);
    return v;
}

//@ cmm_release
static void cmm_release(void *o) {
    CmmHdr *h = (CmmHdr *)o;
    const CmmType *t;
    int64_t i;
    if (--h->rc > 0) return;
    t = h->t;
    switch (t->kind) {
    case CMM_K_ARRAY: case CMM_K_LIST: case CMM_K_STACK: case CMM_K_QUEUE: {
        CmmSeq *s = (CmmSeq *)o;
        if (cmm_is_heap(t->elem)) {
            for (i = 0; i < s->len; i++) cmm_release(s->a[s->head + i].p);
        }
        free(s->a);
        break;
    }
    case CMM_K_SET: case CMM_K_MAP: {
        CmmMap *m = (CmmMap *)o;
        bool hk = cmm_is_heap(t->key);
        bool hv = t->kind == CMM_K_MAP && cmm_is_heap(t->elem);
        for (i = 0; i < m->n; i++) {
            if (!m->e[i].live) continue;
            if (hk) cmm_release(m->e[i].k.p);
            if (hv) cmm_release(m->e[i].v.p);
        }
        free(m->e);
        free(m->idx);
        break;
    }
    case CMM_K_STRUCT: {
        CmmRec *r = (CmmRec *)o;
        for (i = 0; i < t->nfields; i++) {
            if (cmm_is_heap(t->ftypes[i])) cmm_release(r->f[i].p);
        }
        break;
    }
    default:
        break;
    }
    free(o);
}

//@ cmm_val_release
static void cmm_val_release(CmmVal v, const CmmType *t) {
    if (cmm_is_heap(t)) cmm_release(v.p);
}

//@ cmm_swap
/* Store a new owned value into a variable: release the old one. */
static void *cmm_swap(void *old, void *nw) {
    cmm_release(old);
    return nw;
}

//@ cmm_pool provides cmm_pool_v cmm_pool_n cmm_pool_cap
/* Temporaries created while evaluating a statement live in this pool and
   are released when the statement finishes. */
static void **cmm_pool_v = NULL;
static int64_t cmm_pool_n = 0;
static int64_t cmm_pool_cap = 0;

//@ cmm_tmp
static void *cmm_tmp(void *o) {
    if (cmm_pool_n == cmm_pool_cap) {
        cmm_pool_cap = cmm_pool_cap ? cmm_pool_cap * 2 : 64;
        cmm_pool_v = (void **)cmm_grow(cmm_pool_v, (size_t)cmm_pool_cap * sizeof(void *));
    }
    cmm_pool_v[cmm_pool_n++] = o;
    return o;
}

//@ cmm_drain
static void cmm_drain(int64_t mark) {
    while (cmm_pool_n > mark) cmm_release(cmm_pool_v[--cmm_pool_n]);
}

//@ cmm_py_isspace
/* Python's str.isspace() */
static bool cmm_py_isspace(uint32_t c) {
    return (c >= 9 && c <= 13) || (c >= 0x1C && c <= 0x20) || c == 0x85 || c == 0xA0 ||
           c == 0x1680 || (c >= 0x2000 && c <= 0x200A) || c == 0x2028 || c == 0x2029 ||
           c == 0x202F || c == 0x205F || c == 0x3000;
}

//@ cmm_utf8_decode
/* Decode valid UTF-8 into code points; returns the number of code points. */
static int64_t cmm_utf8_decode(const char *p, int64_t n, uint32_t *out) {
    int64_t i = 0, k = 0;
    while (i < n) {
        unsigned char c = (unsigned char)p[i];
        uint32_t cp;
        int len, j;
        if (c < 0x80) { cp = c; len = 1; }
        else if (c < 0xE0) { cp = c & 0x1F; len = 2; }
        else if (c < 0xF0) { cp = c & 0x0F; len = 3; }
        else { cp = c & 0x07; len = 4; }
        for (j = 1; j < len && i + j < n; j++) cp = (cp << 6) | ((unsigned char)p[i + j] & 0x3F);
        out[k++] = cp;
        i += len;
    }
    return k;
}

//@ cmm_put_cp
static void cmm_put_cp(FILE *f, uint32_t c) {
    if (c < 0x80) {
        fputc((int)c, f);
    } else if (c < 0x800) {
        fputc((int)(0xC0 | (c >> 6)), f);
        fputc((int)(0x80 | (c & 0x3F)), f);
    } else if (c < 0x10000) {
        fputc((int)(0xE0 | (c >> 12)), f);
        fputc((int)(0x80 | ((c >> 6) & 0x3F)), f);
        fputc((int)(0x80 | (c & 0x3F)), f);
    } else {
        fputc((int)(0xF0 | (c >> 18)), f);
        fputc((int)(0x80 | ((c >> 12) & 0x3F)), f);
        fputc((int)(0x80 | ((c >> 6) & 0x3F)), f);
        fputc((int)(0x80 | (c & 0x3F)), f);
    }
}

//@ cmm_wrap_print provides cmm_tw_in cmm_tw_w cmm_tw_lt cmm_tw_wp cmm_tw_blank
@@TW_TABLES@@
/* A port of Python's textwrap.fill(text, width=76, initial_indent="  ",
   subsequent_indent="  ") that the interpreter uses for explanations. */
static bool cmm_tw_in(const uint32_t *b, int n, uint32_t c) {
    /* b: sorted boundaries where membership flips (starting outside) */
    int lo = 0, hi = n;
    while (lo < hi) {
        int mid = (lo + hi) / 2;
        if (b[mid] <= c) lo = mid + 1; else hi = mid;
    }
    return (lo & 1) != 0;
}
/* regex \w and \d exactly as Python's re module defines them */
static bool cmm_tw_w(uint32_t c) { return cmm_tw_in(cmm_tw_word, CMM_TW_NWORD, c); }
static bool cmm_tw_lt(uint32_t c) { return cmm_tw_w(c) && !cmm_tw_in(cmm_tw_digit, CMM_TW_NDIGIT, c); }
static bool cmm_tw_wp(uint32_t c) {
    return cmm_tw_w(c) || c == '!' || c == '"' || c == '\'' || c == '&' || c == '.' || c == ',' || c == '?';
}
static bool cmm_tw_blank(const uint32_t *c, int64_t s, int64_t n) {
    int64_t i;
    for (i = 0; i < n; i++) if (!cmm_py_isspace(c[s + i])) return false;
    return true;
}
static void cmm_wrap_print(const char *text) {
    int64_t n0 = (int64_t)strlen(text), nraw, n = 0, i, col = 0, nch = 0, ci = 0, lines = 0;
    uint32_t *raw = (uint32_t *)cmm_alloc(sizeof(uint32_t) * (size_t)(n0 + 1));
    uint32_t *c;
    int64_t *cs, *cl, *ls, *ll;
    nraw = cmm_utf8_decode(text, n0, raw);
    for (i = 0; i < nraw; i++) n += raw[i] == '\t' ? 8 : 1;
    c = (uint32_t *)cmm_alloc(sizeof(uint32_t) * (size_t)(n + 1));
    n = 0;
    for (i = 0; i < nraw; i++) {
        uint32_t x = raw[i];
        if (x == '\t') {
            int64_t k = 8 - (col % 8);
            col += k;
            while (k-- > 0) c[n++] = ' ';
        } else {
            if (x == '\n' || x == '\r') col = 0; else col++;
            c[n++] = (x == '\n' || x == '\r' || x == 0x0B || x == 0x0C) ? ' ' : x;
        }
    }
    cs = (int64_t *)cmm_alloc(sizeof(int64_t) * (size_t)(n + 1));
    cl = (int64_t *)cmm_alloc(sizeof(int64_t) * (size_t)(n + 1));
    ls = (int64_t *)cmm_alloc(sizeof(int64_t) * (size_t)(n + 2));
    ll = (int64_t *)cmm_alloc(sizeof(int64_t) * (size_t)(n + 2));
    i = 0;
    while (i < n) {
        int64_t e, q;
        if (c[i] == ' ') {
            e = i;
            while (e < n && c[e] == ' ') e++;
        } else {
            q = i;
            while (q < n && c[q] == '-') q++;
            if (i > 0 && cmm_tw_wp(c[i - 1]) && q - i >= 2 && q < n && cmm_tw_w(c[q])) {
                e = q;
            } else {
                e = i + 1;
                for (;;) {
                    if (e < n && c[e] == '-' &&
                        ((e >= 2 && cmm_tw_lt(c[e - 2]) && cmm_tw_lt(c[e - 1])) ||
                         (e >= 3 && cmm_tw_lt(c[e - 3]) && c[e - 2] == '-' && cmm_tw_lt(c[e - 1]))) &&
                        e + 1 < n && cmm_tw_lt(c[e + 1]) &&
                        ((e + 2 < n && cmm_tw_lt(c[e + 2])) ||
                         (e + 3 < n && c[e + 2] == '-' && cmm_tw_lt(c[e + 3])))) {
                        e++;
                        break;
                    }
                    if (e >= n || c[e] == ' ') break;
                    if (cmm_tw_wp(c[e - 1]) && c[e] == '-') {
                        q = e;
                        while (q < n && c[q] == '-') q++;
                        if (q - e >= 2 && q < n && cmm_tw_w(c[q])) break;
                    }
                    e++;
                }
            }
        }
        cs[nch] = i;
        cl[nch] = e - i;
        nch++;
        i = e;
    }
    while (ci < nch) {
        int64_t cur = 0, nl = 0, j;
        if (lines > 0 && cmm_tw_blank(c, cs[ci], cl[ci])) ci++;
        while (ci < nch && cur + cl[ci] <= 74) {
            ls[nl] = cs[ci];
            ll[nl] = cl[ci];
            nl++;
            cur += cl[ci];
            ci++;
        }
        if (ci < nch && cl[ci] > 74) {
            int64_t space_left = 74 - cur, end = space_left, h = -1;
            if (cl[ci] > space_left) {
                for (j = space_left - 1; j >= 0; j--) {
                    if (c[cs[ci] + j] == '-') { h = j; break; }
                }
                if (h > 0) {
                    for (j = 0; j < h; j++) {
                        if (c[cs[ci] + j] != '-') { end = h + 1; break; }
                    }
                }
            }
            ls[nl] = cs[ci];
            ll[nl] = end;
            nl++;
            cs[ci] += end;
            cl[ci] -= end;
        }
        if (nl > 0 && cmm_tw_blank(c, ls[nl - 1], ll[nl - 1])) nl--;
        if (nl > 0) {
            fputs("  ", stderr);
            for (j = 0; j < nl; j++) {
                int64_t k;
                for (k = 0; k < ll[j]; k++) cmm_put_cp(stderr, c[ls[j] + k]);
            }
            fputc('\n', stderr);
            lines++;
        }
    }
    if (lines == 0) fputc('\n', stderr);
    free(raw); free(c); free(cs); free(cl); free(ls); free(ll);
}

//@ cmm_snippet
/* Source line with a caret, exactly like the interpreter's renderer. */
static void cmm_snippet(int line, int col) {
    const char *src = (line >= 1 && line <= CMM_NUM_SOURCE_LINES) ? cmm_source_lines[line - 1] : "";
    int64_t n0 = (int64_t)strlen(src), n, start = 0, end, dcol = col, i;
    uint32_t *cp = (uint32_t *)cmm_alloc(sizeof(uint32_t) * (size_t)(n0 + 1));
    int gw = 1, t, pre = 0, suf = 0;
    n = cmm_utf8_decode(src, n0, cp);
    end = n;
    for (t = line; t >= 10; t /= 10) gw++;
    if (n > 100) {
        start = col - 40 > 0 ? col - 40 : 0;
        end = start + 80 < n ? start + 80 : n;
        pre = start > 0 ? 3 : 0;
        suf = end < n;
        dcol = col - start + pre;
    }
    for (i = 0; i <= gw; i++) fputc(' ', stderr);
    fputs("|\n", stderr);
    fprintf(stderr, "%*d | ", gw, line);
    if (pre) fputs("...", stderr);
    for (i = start; i < end; i++) cmm_put_cp(stderr, cp[i]);
    if (suf) fputs("...", stderr);
    fputc('\n', stderr);
    for (i = 0; i <= gw; i++) fputc(' ', stderr);
    fputs("| ", stderr);
    for (i = 0; i < dcol - 1; i++) {
        int64_t k = start + (i - pre);
        bool tab = i >= pre && k < end && cp[k] == '\t';
        fputc(tab ? '\t' : ' ', stderr);
    }
    fputs("^\n", stderr);
    free(cp);
}

//@ cmm_cstr_dup
static char *cmm_cstr_dup(const char *s) {
    size_t n = strlen(s);
    char *d = (char *)cmm_alloc(n + 1);
    memcpy(d, s, n + 1);
    return d;
}

//@ cmm_replace_all
/* Python's str.replace(old, new) on C strings (old is never empty). */
static char *cmm_replace_all(const char *s, const char *from, const char *to) {
    CmmBuf b = {NULL, 0, 0};
    size_t fl = strlen(from), tl = strlen(to);
    const char *p = s, *q;
    while ((q = strstr(p, from)) != NULL) {
        cmm_buf_put(&b, p, (int64_t)(q - p));
        cmm_buf_put(&b, to, (int64_t)tl);
        p = q + fl;
    }
    cmm_buf_put(&b, p, (int64_t)strlen(p));
    return b.p;
}

//@ cmm_tpl_render
/* Same as Explanation.render_what/render_fix for template strings:
   substitute each detail in order, then turn leftover {name} into <name>. */
static char *cmm_tpl_render(const char *tpl, int nd, const char *const *dk, const char *const *dv) {
    char *cur = cmm_cstr_dup(tpl), *next, key[80];
    CmmBuf b = {NULL, 0, 0};
    int i;
    int64_t j = 0, n;
    for (i = 0; i < nd; i++) {
        snprintf(key, sizeof key, "{%s}", dk[i]);
        next = cmm_replace_all(cur, key, dv[i]);
        free(cur);
        cur = next;
    }
    n = (int64_t)strlen(cur);
    cmm_buf_put(&b, "", 0);
    while (j < n) {
        if (cur[j] == '{') {
            int64_t k = j + 1;
            while (k < n && (cur[k] == '_' || (cur[k] >= '0' && cur[k] <= '9') ||
                             (cur[k] >= 'a' && cur[k] <= 'z') || (cur[k] >= 'A' && cur[k] <= 'Z'))) k++;
            if (k > j + 1 && k < n && cur[k] == '}') {
                cmm_buf_put(&b, "<", 1);
                cmm_buf_put(&b, cur + j + 1, k - j - 1);
                cmm_buf_put(&b, ">", 1);
                j = k + 1;
                continue;
            }
        }
        cmm_buf_put(&b, cur + j, 1);
        j++;
    }
    free(cur);
    return b.p;
}

//@ cmm_expl_text
static char *cmm_expl_text(int code, int field, int nd, const char *const *dk, const char *const *dv) {
    const char *tpl = field ? cmm_expl_fix[code] : cmm_expl_what[code];
    int mode = field ? cmm_expl_fix_mode[code] : cmm_expl_what_mode[code];
    int i;
    if (mode == 1) {
        const char *kind = "";
        for (i = 0; i < nd; i++) if (strcmp(dk[i], "kind") == 0) kind = dv[i];
        for (i = 0; cmm_expl_variants[i].text != NULL; i++) {
            if (cmm_expl_variants[i].code == code && cmm_expl_variants[i].field == field &&
                strcmp(cmm_expl_variants[i].kind, kind) == 0) {
                return cmm_cstr_dup(cmm_expl_variants[i].text);
            }
        }
        return cmm_cstr_dup("");
    }
    return cmm_tpl_render(tpl, nd, dk, dv);
}

//@ cmm_fail
/* Report a runtime error exactly like the interpreter does, then exit 2. */
static void cmm_fail(int code, const char *msg, int line, int col, int nd, const char *const *dk, const char *const *dv) {
    fflush(stdout);
    fprintf(stderr, "%s:%d:%d: runtime error: %s\n", cmm_source_path, line, col, msg);
    cmm_snippet(line, col);
    if (code >= 1 && code <= 16 && cmm_expl_what[code] != NULL) {
        char *what = cmm_expl_text(code, 0, nd, dk, dv);
        char *fix = cmm_expl_text(code, 1, nd, dk, dv);
        fputs("what went wrong:\n", stderr);
        cmm_wrap_print(what);
        fputs("how to fix:\n", stderr);
        cmm_wrap_print(fix);
        fputs(cmm_expl_example[code], stderr);
        free(what);
        free(fix);
    }
    fflush(stderr);
    exit(2);
}

//@ cmm_fail_size
static void cmm_fail_size(int line, int col) {
    const char *k[1] = {"limit"};
    const char *v[1] = {"10000000"};
    cmm_fail(13, "collection size limit exceeded (10000000)", line, col, 1, k, v);
}

//@ cmm_fail_index
static void cmm_fail_index(int64_t idx, int64_t len, const char *kind, int line, int col) {
    char msg[128], a[32], b[32], c[32];
    const char *k[4] = {"index", "length", "max_index", "kind"};
    const char *v[4];
    snprintf(msg, sizeof msg, "index out of range (index %" PRId64 ", length %" PRId64 ")", idx, len);
    snprintf(a, sizeof a, "%" PRId64, idx);
    snprintf(b, sizeof b, "%" PRId64, len);
    snprintf(c, sizeof c, "%" PRId64, len > 0 ? len - 1 : (int64_t)0);
    v[0] = a; v[1] = b; v[2] = c; v[3] = kind;
    cmm_fail(6, msg, line, col, 4, k, v);
}

//@ cmm_fail_arg
static void cmm_fail_arg(const char *fn, const char *reason, int line, int col) {
    CmmBuf b = {NULL, 0, 0};
    const char *k[2] = {"name", "reason"};
    const char *v[2];
    cmm_buf_cstr(&b, "invalid argument to '");
    cmm_buf_cstr(&b, fn);
    cmm_buf_cstr(&b, "': ");
    cmm_buf_cstr(&b, reason);
    v[0] = fn; v[1] = reason;
    cmm_fail(16, b.p, line, col, 2, k, v);
}

//@ cmm_fail_empty
static void cmm_fail_empty(const char *op, const CmmType *t, int line, int col) {
    char msg[64];
    const char *kind = cmm_kind_name(t);
    const char *k[1] = {"kind"};
    const char *v[1];
    v[0] = kind;
    snprintf(msg, sizeof msg, "%s on empty %s", op, kind);
    cmm_fail(12, msg, line, col, 1, k, v);
}

//@ cmm_kind_name
static const char *cmm_kind_name(const CmmType *t) {
    switch (t->kind) {
    case CMM_K_ARRAY: return "array";
    case CMM_K_LIST: return "list";
    case CMM_K_STACK: return "stack";
    case CMM_K_QUEUE: return "queue";
    case CMM_K_SET: return "set";
    case CMM_K_MAP: return "map";
    default: return "string";
    }
}

//@ cmm_add
static int64_t cmm_add(int64_t a, int64_t b, int line, int col) {
    if ((b > 0 && a > INT64_MAX - b) || (b < 0 && a < INT64_MIN - b)) {
        cmm_fail(1, "integer overflow", line, col, 0, NULL, NULL);
    }
    return a + b;
}

//@ cmm_sub
static int64_t cmm_sub(int64_t a, int64_t b, int line, int col) {
    if ((b < 0 && a > INT64_MAX + b) || (b > 0 && a < INT64_MIN + b)) {
        cmm_fail(1, "integer overflow", line, col, 0, NULL, NULL);
    }
    return a - b;
}

//@ cmm_mul
static int64_t cmm_mul(int64_t a, int64_t b, int line, int col) {
    if (a == 0 || b == 0) return 0;
    if (a > 0) {
        if (b > 0) {
            if (a > INT64_MAX / b) cmm_fail(1, "integer overflow", line, col, 0, NULL, NULL);
        } else {
            if (b < INT64_MIN / a) cmm_fail(1, "integer overflow", line, col, 0, NULL, NULL);
        }
    } else {
        if (b > 0) {
            if (a < INT64_MIN / b) cmm_fail(1, "integer overflow", line, col, 0, NULL, NULL);
        } else {
            if (a == INT64_MIN || b == INT64_MIN) cmm_fail(1, "integer overflow", line, col, 0, NULL, NULL);
            else if (a < INT64_MAX / b) cmm_fail(1, "integer overflow", line, col, 0, NULL, NULL);
        }
    }
    return a * b;
}

//@ cmm_div
static int64_t cmm_div(int64_t a, int64_t b, int line, int col) {
    if (b == 0) cmm_fail(2, "division by zero", line, col, 0, NULL, NULL);
    if (a == INT64_MIN && b == -1) cmm_fail(1, "integer overflow", line, col, 0, NULL, NULL);
    return a / b;
}

//@ cmm_mod
static int64_t cmm_mod(int64_t a, int64_t b, int line, int col) {
    if (b == 0) cmm_fail(3, "modulo by zero", line, col, 0, NULL, NULL);
    if (a == INT64_MIN && b == -1) return 0;
    return a % b;
}

//@ cmm_neg
static int64_t cmm_neg(int64_t a, int line, int col) {
    if (a == INT64_MIN) cmm_fail(1, "integer overflow", line, col, 0, NULL, NULL);
    return -a;
}

//@ cmm_fcheck
static double cmm_fcheck(double r, int line, int col) {
    if (r > DBL_MAX || r < -DBL_MAX) cmm_fail(4, "float overflow", line, col, 0, NULL, NULL);
    return r;
}

//@ cmm_fadd
static double cmm_fadd(double a, double b, int line, int col) { return cmm_fcheck(a + b, line, col); }

//@ cmm_fsub
static double cmm_fsub(double a, double b, int line, int col) { return cmm_fcheck(a - b, line, col); }

//@ cmm_fmul
static double cmm_fmul(double a, double b, int line, int col) { return cmm_fcheck(a * b, line, col); }

//@ cmm_fdiv
static double cmm_fdiv(double a, double b, int line, int col) {
    if (b == 0.0) cmm_fail(2, "division by zero", line, col, 0, NULL, NULL);
    return cmm_fcheck(a / b, line, col);
}

//@ cmm_fneg
static double cmm_fneg(double a, int line, int col) { return cmm_fcheck(-a, line, col); }

//@ cmm_fmt_float
/* Shortest round-trip float formatting, Section 9.1 (out has room for 40). */
static void cmm_fmt_float(char *out, double v) {
    uint64_t u;
    bool is_neg;
    double abs_v;
    char buf[64], D[64];
    int chosen_p = -1, d_len = 0, E, out_len = 0, p, i;
    char *e_ptr, *q;
    memcpy(&u, &v, sizeof(u));
    is_neg = ((u >> 63) & 1) != 0;
    if (v == 0.0) {
        strcpy(out, is_neg ? "-0.0" : "0.0");
        return;
    }
    abs_v = is_neg ? -v : v;
    for (p = 1; p <= 17; p++) {
        snprintf(buf, sizeof(buf), "%.*e", p - 1, abs_v);
        if (strtod(buf, NULL) == abs_v) { chosen_p = p; break; }
    }
    if (chosen_p == -1) snprintf(buf, sizeof(buf), "%.16e", abs_v);
    e_ptr = strchr(buf, 'e');
    for (q = buf; q < e_ptr; q++) if (*q >= '0' && *q <= '9') D[d_len++] = *q;
    while (d_len > 1 && D[d_len - 1] == '0') d_len--;
    D[d_len] = '\0';
    E = atoi(e_ptr + 1);
    if (is_neg) out[out_len++] = '-';
    if (E >= -4 && E < 16) {
        if (E >= 0) {
            int int_part_len = E + 1;
            if (d_len >= int_part_len) {
                for (i = 0; i < int_part_len; i++) out[out_len++] = D[i];
                out[out_len++] = '.';
                if (d_len > int_part_len) {
                    for (i = int_part_len; i < d_len; i++) out[out_len++] = D[i];
                } else {
                    out[out_len++] = '0';
                }
            } else {
                for (i = 0; i < d_len; i++) out[out_len++] = D[i];
                for (i = 0; i < int_part_len - d_len; i++) out[out_len++] = '0';
                out[out_len++] = '.';
                out[out_len++] = '0';
            }
        } else {
            out[out_len++] = '0';
            out[out_len++] = '.';
            for (i = 0; i < -E - 1; i++) out[out_len++] = '0';
            for (i = 0; i < d_len; i++) out[out_len++] = D[i];
        }
    } else {
        out[out_len++] = D[0];
        out[out_len++] = '.';
        if (d_len > 1) {
            for (i = 1; i < d_len; i++) out[out_len++] = D[i];
        } else {
            out[out_len++] = '0';
        }
        out[out_len++] = 'e';
        out[out_len++] = E >= 0 ? '+' : '-';
        if (E < 0) E = -E;
        if (E < 10) out[out_len++] = '0';
        out_len += snprintf(out + out_len, 8, "%d", E);
    }
    out[out_len] = '\0';
}

//@ cmm_print_float
static void cmm_print_float(double v) {
    char out[48];
    cmm_fmt_float(out, v);
    fputs(out, stdout);
    fputc('\n', stdout);
}

//@ cmm_print_str
static void cmm_print_str(const CmmStr *s) {
    fwrite(s->s, 1, (size_t)s->len, stdout);
    fputc('\n', stdout);
}

//@ cmm_buf_put
static void cmm_buf_put(CmmBuf *b, const char *s, int64_t n) {
    if (b->len + n + 1 > b->cap) {
        int64_t c = b->cap ? b->cap : 64;
        while (c < b->len + n + 1) c *= 2;
        b->p = (char *)cmm_grow(b->p, (size_t)c);
        b->cap = c;
    }
    if (n > 0) memcpy(b->p + b->len, s, (size_t)n);
    b->len += n;
    b->p[b->len] = '\0';
}

//@ cmm_buf_cstr
static void cmm_buf_cstr(CmmBuf *b, const char *s) { cmm_buf_put(b, s, (int64_t)strlen(s)); }

//@ cmm_fmt
/* Section 9 / A6.7 value formatting (nested: strings shown quoted). */
static void cmm_fmt(CmmBuf *b, CmmVal v, const CmmType *t, bool nested) {
    char tmp[64];
    int64_t i;
    bool first = true;
    switch (t->kind) {
    case CMM_K_INT:
        snprintf(tmp, sizeof tmp, "%" PRId64, v.i);
        cmm_buf_cstr(b, tmp);
        break;
    case CMM_K_FLOAT:
        cmm_fmt_float(tmp, v.f);
        cmm_buf_cstr(b, tmp);
        break;
    case CMM_K_BOOL:
        cmm_buf_cstr(b, v.b ? "true" : "false");
        break;
    case CMM_K_STRING: {
        const CmmStr *s = (const CmmStr *)v.p;
        if (!nested) {
            cmm_buf_put(b, s->s, s->len);
            break;
        }
        cmm_buf_put(b, "\"", 1);
        for (i = 0; i < s->len; i++) {
            char ch = s->s[i];
            if (ch == '\\') cmm_buf_put(b, "\\\\", 2);
            else if (ch == '"') cmm_buf_put(b, "\\\"", 2);
            else if (ch == '\n') cmm_buf_put(b, "\\n", 2);
            else if (ch == '\t') cmm_buf_put(b, "\\t", 2);
            else if (ch == '\r') cmm_buf_put(b, "\\r", 2);
            else cmm_buf_put(b, &ch, 1);
        }
        cmm_buf_put(b, "\"", 1);
        break;
    }
    case CMM_K_ARRAY: case CMM_K_LIST: case CMM_K_STACK: case CMM_K_QUEUE: {
        const CmmSeq *s = (const CmmSeq *)v.p;
        if (t->kind == CMM_K_STACK) cmm_buf_cstr(b, "stack");
        else if (t->kind == CMM_K_QUEUE) cmm_buf_cstr(b, "queue");
        cmm_buf_put(b, "[", 1);
        for (i = 0; i < s->len; i++) {
            if (i) cmm_buf_put(b, ", ", 2);
            cmm_fmt(b, s->a[s->head + i], t->elem, true);
        }
        cmm_buf_put(b, "]", 1);
        break;
    }
    case CMM_K_SET: case CMM_K_MAP: {
        const CmmMap *m = (const CmmMap *)v.p;
        cmm_buf_put(b, "{", 1);
        for (i = 0; i < m->n; i++) {
            if (!m->e[i].live) continue;
            if (!first) cmm_buf_put(b, ", ", 2);
            first = false;
            cmm_fmt(b, m->e[i].k, t->key, true);
            if (t->kind == CMM_K_MAP) {
                cmm_buf_put(b, ": ", 2);
                cmm_fmt(b, m->e[i].v, t->elem, true);
            }
        }
        cmm_buf_put(b, "}", 1);
        break;
    }
    default: {
        const CmmRec *r = (const CmmRec *)v.p;
        cmm_buf_cstr(b, t->name);
        if (t->nfields == 0) {
            cmm_buf_cstr(b, " {}");
            break;
        }
        cmm_buf_cstr(b, " { ");
        for (i = 0; i < t->nfields; i++) {
            if (i) cmm_buf_put(b, ", ", 2);
            cmm_buf_cstr(b, t->fnames[i]);
            cmm_buf_put(b, ": ", 2);
            cmm_fmt(b, r->f[i], t->ftypes[i], true);
        }
        cmm_buf_cstr(b, " }");
        break;
    }
    }
}

//@ cmm_print_val
static void cmm_print_val(CmmVal v, const CmmType *t) {
    CmmBuf b = {NULL, 0, 0};
    cmm_fmt(&b, v, t, false);
    cmm_buf_put(&b, "\n", 1);
    fwrite(b.p, 1, (size_t)b.len, stdout);
    free(b.p);
}

//@ cmm_utf8_count
static int64_t cmm_utf8_count(const char *p, int64_t n) {
    int64_t i, c = 0;
    for (i = 0; i < n; i++) if (((unsigned char)p[i] & 0xC0) != 0x80) c++;
    return c;
}

//@ cmm_str_alloc
/* New string with room for len bytes (filled in by the caller). */
static CmmStr *cmm_str_alloc(int64_t len) {
    CmmStr *s = (CmmStr *)cmm_alloc(sizeof(CmmStr) + (size_t)len + 1);
    char *d = (char *)(s + 1);
    s->h.rc = 1;
    s->h.t = &cmm_t_string;
    s->len = len;
    s->nchars = 0;
    s->s = d;
    d[len] = '\0';
    return s;
}

//@ cmm_str_from
static CmmStr *cmm_str_from(const char *p, int64_t n) {
    CmmStr *s = cmm_str_alloc(n);
    if (n > 0) memcpy((char *)(s + 1), p, (size_t)n);
    s->nchars = cmm_utf8_count(p, n);
    return s;
}

//@ cmm_str_of
/* str(value) */
static CmmStr *cmm_str_of(CmmVal v, const CmmType *t) {
    CmmBuf b = {NULL, 0, 0};
    CmmStr *s;
    cmm_fmt(&b, v, t, false);
    s = cmm_str_from(b.p ? b.p : "", b.len);
    free(b.p);
    return s;
}

//@ cmm_ascii_str provides cmm_ascii_strs cmm_ascii_ready cmm_ascii_bytes
/* Shared one-character ASCII strings (never freed). */
static CmmStr cmm_ascii_strs[128];
static bool cmm_ascii_ready = false;
static char cmm_ascii_bytes[256];
static CmmStr *cmm_ascii_str(int c) {
    if (!cmm_ascii_ready) {
        int i;
        for (i = 0; i < 128; i++) {
            cmm_ascii_bytes[2 * i] = (char)i;
            cmm_ascii_bytes[2 * i + 1] = '\0';
            cmm_ascii_strs[i].h.rc = CMM_IMMORTAL;
            cmm_ascii_strs[i].h.t = &cmm_t_string;
            cmm_ascii_strs[i].len = 1;
            cmm_ascii_strs[i].nchars = 1;
            cmm_ascii_strs[i].s = &cmm_ascii_bytes[2 * i];
        }
        cmm_ascii_ready = true;
    }
    return (CmmStr *)cmm_retain(&cmm_ascii_strs[c]);
}

//@ cmm_str_offset
/* Byte offset of code point i (0 <= i <= nchars). */
static int64_t cmm_str_offset(const CmmStr *s, int64_t i) {
    int64_t b = 0;
    if (s->len == s->nchars) return i;
    while (i > 0) {
        b++;
        while (b < s->len && ((unsigned char)s->s[b] & 0xC0) == 0x80) b++;
        i--;
    }
    return b;
}

//@ cmm_str_bytes
/* New string from bytes [a, b) of s holding nchars code points. */
static CmmStr *cmm_str_bytes(const CmmStr *s, int64_t a, int64_t b, int64_t nchars) {
    CmmStr *r;
    if (b - a == 1 && (unsigned char)s->s[a] < 128) return cmm_ascii_str((unsigned char)s->s[a]);
    r = cmm_str_alloc(b - a);
    if (b > a) memcpy((char *)(r + 1), s->s + a, (size_t)(b - a));
    r->nchars = nchars;
    return r;
}

//@ cmm_str_slice
/* Code points [a, b) of s. */
static CmmStr *cmm_str_slice(const CmmStr *s, int64_t a, int64_t b) {
    int64_t oa = cmm_str_offset(s, a);
    int64_t ob = cmm_str_offset(s, b);
    return cmm_str_bytes(s, oa, ob, b - a);
}

//@ cmm_str_char
static CmmStr *cmm_str_char(const CmmStr *s, int64_t i, int line, int col) {
    if (i < 0 || i >= s->nchars) cmm_fail_index(i, s->nchars, "string", line, col);
    return cmm_str_slice(s, i, i + 1);
}

//@ cmm_str_next_char
/* The character starting at byte *off; advances *off past it. */
static CmmStr *cmm_str_next_char(const CmmStr *s, int64_t *off) {
    int64_t a = *off, b = a + 1;
    while (b < s->len && ((unsigned char)s->s[b] & 0xC0) == 0x80) b++;
    *off = b;
    return cmm_str_bytes(s, a, b, 1);
}

//@ cmm_str_eq
static bool cmm_str_eq(const CmmStr *a, const CmmStr *b) {
    return a == b || (a->len == b->len && memcmp(a->s, b->s, (size_t)a->len) == 0);
}

//@ cmm_str_cmp
/* Code point order (UTF-8 byte order is the same). */
static int cmm_str_cmp(const CmmStr *a, const CmmStr *b) {
    int64_t n = a->len < b->len ? a->len : b->len;
    int c = n > 0 ? memcmp(a->s, b->s, (size_t)n) : 0;
    if (c != 0) return c < 0 ? -1 : 1;
    return (a->len > b->len) - (a->len < b->len);
}

//@ cmm_str_concat
static CmmStr *cmm_str_concat(const CmmStr *a, const CmmStr *b, int line, int col) {
    CmmStr *s;
    if (a->nchars + b->nchars > CMM_MAX_SIZE) cmm_fail_size(line, col);
    s = cmm_str_alloc(a->len + b->len);
    if (a->len > 0) memcpy((char *)(s + 1), a->s, (size_t)a->len);
    if (b->len > 0) memcpy((char *)(s + 1) + a->len, b->s, (size_t)b->len);
    s->nchars = a->nchars + b->nchars;
    return s;
}

//@ cmm_str_find_bytes
static int64_t cmm_str_find_bytes(const CmmStr *h, const CmmStr *n, int64_t from) {
    int64_t i;
    if (n->len == 0) return from <= h->len ? from : -1;
    for (i = from; i + n->len <= h->len; i++) {
        if (h->s[i] == n->s[0] && memcmp(h->s + i, n->s, (size_t)n->len) == 0) return i;
    }
    return -1;
}

//@ cmm_str_contains
static bool cmm_str_contains(const CmmStr *h, const CmmStr *n) { return cmm_str_find_bytes(h, n, 0) >= 0; }

//@ cmm_str_find
static int64_t cmm_str_find(const CmmStr *h, const CmmStr *n) {
    int64_t b = cmm_str_find_bytes(h, n, 0);
    if (b < 0) return -1;
    return h->len == h->nchars ? b : cmm_utf8_count(h->s, b);
}

//@ cmm_str_starts_with
static bool cmm_str_starts_with(const CmmStr *s, const CmmStr *p) {
    return p->len <= s->len && memcmp(s->s, p->s, (size_t)p->len) == 0;
}

//@ cmm_str_ends_with
static bool cmm_str_ends_with(const CmmStr *s, const CmmStr *p) {
    return p->len <= s->len && memcmp(s->s + s->len - p->len, p->s, (size_t)p->len) == 0;
}

//@ cmm_str_substring
static CmmStr *cmm_str_substring(const CmmStr *s, int64_t a, int64_t b, int line, int col) {
    if (a < 0 || a > s->nchars) cmm_fail_index(a, s->nchars, "string", line, col);
    if (b > s->nchars || b < 0) cmm_fail_index(b, s->nchars, "string", line, col);
    if (b < a) {
        char r[128];
        snprintf(r, sizeof r, "end (%" PRId64 ") is before start (%" PRId64 ")", b, a);
        cmm_fail_arg("substring", r, line, col);
    }
    return cmm_str_slice(s, a, b);
}

//@ cmm_str_case provides cmm_case_map cmm_case_prop
/* upper() / lower(): the same Unicode case mapping as Python's str.upper()
   and str.lower(), including multi-character results and final sigma. */
@@CASE_TABLES@@
static int cmm_case_map(uint32_t c, bool up, uint32_t *out) {
    const uint32_t *runs = up ? cmm_up_runs : cmm_lo_runs;
    const uint32_t *multi = up ? cmm_up_multi : cmm_lo_multi;
    int nr = up ? CMM_UP_NRUNS : CMM_LO_NRUNS, nm = up ? CMM_UP_NMULTI : CMM_LO_NMULTI;
    int lo = 0, hi = nm;
    while (lo < hi) {
        int mid = (lo + hi) / 2;
        if (multi[mid * 4] < c) lo = mid + 1; else hi = mid;
    }
    if (lo < nm && multi[lo * 4] == c) {
        int k = 0;
        while (k < 3 && multi[lo * 4 + 1 + k] != 0) { out[k] = multi[lo * 4 + 1 + k]; k++; }
        return k;
    }
    lo = 0; hi = nr;
    while (lo < hi) {
        int mid = (lo + hi) / 2;
        if (runs[mid * 4] <= c) lo = mid + 1; else hi = mid;
    }
    if (lo > 0) {
        const uint32_t *rn = runs + (lo - 1) * 4;
        uint32_t off = c - rn[0];
        if (off < rn[1] * rn[2] && off % rn[2] == 0) {
            out[0] = (uint32_t)((int64_t)c + (int64_t)(int32_t)rn[3]);
            return 1;
        }
    }
    out[0] = c;
    return 1;
}
static bool cmm_case_prop(const uint32_t *b, int n, uint32_t c) {
    int lo = 0, hi = n;
    while (lo < hi) {
        int mid = (lo + hi) / 2;
        if (b[mid] <= c) lo = mid + 1; else hi = mid;
    }
    return (lo & 1) != 0;
}
static CmmStr *cmm_str_case(const CmmStr *s, bool up) {
    CmmStr *r;
    CmmBuf b = {NULL, 0, 0};
    uint32_t *cp, out[3];
    int64_t n, i, chars = 0;
    if (s->len == s->nchars) {
        char *d;
        r = cmm_str_alloc(s->len);
        d = (char *)(r + 1);
        for (i = 0; i < s->len; i++) {
            char c = s->s[i];
            if (up && c >= 'a' && c <= 'z') c = (char)(c - 32);
            else if (!up && c >= 'A' && c <= 'Z') c = (char)(c + 32);
            d[i] = c;
        }
        r->nchars = s->nchars;
        return r;
    }
    cp = (uint32_t *)cmm_alloc(sizeof(uint32_t) * (size_t)(s->nchars + 1));
    n = cmm_utf8_decode(s->s, s->len, cp);
    cmm_buf_put(&b, "", 0);
    for (i = 0; i < n; i++) {
        int k, j;
        if (!up && cp[i] == 0x3A3) {
            /* Final sigma: cased case-ignorable* SIGMA !(case-ignorable* cased) */
            int64_t q = i - 1;
            bool fin;
            while (q >= 0 && cmm_case_prop(cmm_ci_tab, CMM_CI_N, cp[q])) q--;
            fin = q >= 0 && cmm_case_prop(cmm_cased_tab, CMM_CASED_N, cp[q]);
            if (fin && i + 1 < n) {
                q = i + 1;
                while (q < n && cmm_case_prop(cmm_ci_tab, CMM_CI_N, cp[q])) q++;
                fin = q == n || !cmm_case_prop(cmm_cased_tab, CMM_CASED_N, cp[q]);
            }
            out[0] = fin ? 0x3C2 : 0x3C3;
            k = 1;
        } else {
            k = cmm_case_map(cp[i], up, out);
        }
        for (j = 0; j < k; j++) {
            char e[4];
            uint32_t c = out[j];
            int len;
            if (c < 0x80) { e[0] = (char)c; len = 1; }
            else if (c < 0x800) { e[0] = (char)(0xC0 | (c >> 6)); e[1] = (char)(0x80 | (c & 0x3F)); len = 2; }
            else if (c < 0x10000) { e[0] = (char)(0xE0 | (c >> 12)); e[1] = (char)(0x80 | ((c >> 6) & 0x3F)); e[2] = (char)(0x80 | (c & 0x3F)); len = 3; }
            else { e[0] = (char)(0xF0 | (c >> 18)); e[1] = (char)(0x80 | ((c >> 12) & 0x3F)); e[2] = (char)(0x80 | ((c >> 6) & 0x3F)); e[3] = (char)(0x80 | (c & 0x3F)); len = 4; }
            cmm_buf_put(&b, e, len);
            chars++;
        }
    }
    free(cp);
    r = cmm_str_alloc(b.len);
    memcpy((char *)(r + 1), b.p, (size_t)b.len);
    r->nchars = chars;
    free(b.p);
    return r;
}

//@ cmm_is_space
static bool cmm_is_space(char c) {
    return c == ' ' || c == '\t' || c == '\n' || c == '\r' || c == '\f' || c == '\v';
}

//@ cmm_str_trim
static CmmStr *cmm_str_trim(const CmmStr *s) {
    int64_t a = 0, b = s->len;
    while (a < b && cmm_is_space(s->s[a])) a++;
    while (b > a && cmm_is_space(s->s[b - 1])) b--;
    if (a == 0 && b == s->len) return (CmmStr *)cmm_retain((void *)s);
    return cmm_str_from(s->s + a, b - a);
}

//@ cmm_seq_append
/* Append an owned value (no size check: used to build results). */
static void cmm_seq_append(CmmSeq *s, CmmVal v) {
    cmm_seq_reserve(s);
    s->a[s->head + s->len++] = v;
}

//@ cmm_str_split
static CmmSeq *cmm_str_split(const CmmStr *s, const CmmStr *sep, const CmmType *lt, int line, int col) {
    CmmSeq *out;
    int64_t start = 0, i = 0;
    if (sep->len == 0) cmm_fail_arg("split", "separator must not be empty (use words() to split on spaces)", line, col);
    out = cmm_seq_new(lt, 4);
    while (i + sep->len <= s->len) {
        if (memcmp(s->s + i, sep->s, (size_t)sep->len) == 0) {
            cmm_seq_append(out, cmm_vp(cmm_str_from(s->s + start, i - start)));
            i += sep->len;
            start = i;
        } else {
            i++;
        }
    }
    cmm_seq_append(out, cmm_vp(cmm_str_from(s->s + start, s->len - start)));
    return out;
}

//@ cmm_str_words
static CmmSeq *cmm_str_words(const CmmStr *s, const CmmType *lt) {
    CmmSeq *out = cmm_seq_new(lt, 4);
    int64_t i = 0, j;
    while (i < s->len) {
        while (i < s->len && cmm_is_space(s->s[i])) i++;
        if (i >= s->len) break;
        j = i;
        while (j < s->len && !cmm_is_space(s->s[j])) j++;
        cmm_seq_append(out, cmm_vp(cmm_str_from(s->s + i, j - i)));
        i = j;
    }
    return out;
}

//@ cmm_str_replace
static CmmStr *cmm_str_replace(const CmmStr *s, const CmmStr *old, const CmmStr *nw, int line, int col) {
    int64_t count = 0, i = 0, j, total;
    CmmBuf b = {NULL, 0, 0};
    CmmStr *r;
    if (old->len == 0) cmm_fail_arg("replace", "text to replace must not be empty", line, col);
    while ((j = cmm_str_find_bytes(s, old, i)) >= 0) { count++; i = j + old->len; }
    total = s->nchars + count * (nw->nchars - old->nchars);
    if (total > CMM_MAX_SIZE) cmm_fail_size(line, col);
    if (count == 0) return (CmmStr *)cmm_retain((void *)s);
    i = 0;
    cmm_buf_put(&b, "", 0);
    while ((j = cmm_str_find_bytes(s, old, i)) >= 0) {
        cmm_buf_put(&b, s->s + i, j - i);
        cmm_buf_put(&b, nw->s, nw->len);
        i = j + old->len;
    }
    cmm_buf_put(&b, s->s + i, s->len - i);
    r = cmm_str_alloc(b.len);
    memcpy((char *)(r + 1), b.p, (size_t)b.len);
    r->nchars = total;
    free(b.p);
    return r;
}

//@ cmm_str_join
static CmmStr *cmm_str_join(const CmmSeq *parts, const CmmStr *sep, int line, int col) {
    int64_t i, bytes = 0, chars = 0;
    CmmStr *r;
    char *d;
    for (i = 0; i < parts->len; i++) {
        const CmmStr *p = (const CmmStr *)parts->a[parts->head + i].p;
        bytes += p->len;
        chars += p->nchars;
        if (i > 0) { bytes += sep->len; chars += sep->nchars; }
    }
    if (chars > CMM_MAX_SIZE) cmm_fail_size(line, col);
    r = cmm_str_alloc(bytes);
    d = (char *)(r + 1);
    for (i = 0; i < parts->len; i++) {
        const CmmStr *p = (const CmmStr *)parts->a[parts->head + i].p;
        if (i > 0) { memcpy(d, sep->s, (size_t)sep->len); d += sep->len; }
        memcpy(d, p->s, (size_t)p->len);
        d += p->len;
    }
    r->nchars = chars;
    return r;
}

//@ cmm_str_minmax
static CmmStr *cmm_str_minmax(const CmmStr *a, const CmmStr *b, bool mx) {
    int c = cmm_str_cmp(b, a);
    return (CmmStr *)((mx ? c > 0 : c < 0) ? b : a);
}

//@ cmm_imin
static int64_t cmm_imin(int64_t a, int64_t b) { return b < a ? b : a; }

//@ cmm_imax
static int64_t cmm_imax(int64_t a, int64_t b) { return b > a ? b : a; }

//@ cmm_fmin
static double cmm_fmin(double a, double b) { return b < a ? b : a; }

//@ cmm_fmax
static double cmm_fmax(double a, double b) { return b > a ? b : a; }

//@ cmm_iabs
static int64_t cmm_iabs(int64_t x, int line, int col) {
    if (x == INT64_MIN) cmm_fail(1, "integer overflow", line, col, 0, NULL, NULL);
    return x < 0 ? -x : x;
}

//@ cmm_fabs
static double cmm_fabs(double x) { return (x < 0.0 || (x == 0.0 && 1.0 / x < 0.0)) ? -x : x; }

//@ cmm_to_int
/* to_int(x): truncate toward zero. */
static int64_t cmm_to_int(double x, int line, int col) {
    if (x != x) cmm_fail_arg("to_int", "value is not a number", line, col);
    if (x >= 9223372036854775808.0 || x < -9223372036854775808.0) cmm_fail(1, "integer overflow", line, col, 0, NULL, NULL);
    return (int64_t)x;
}

//@ cmm_floor
static int64_t cmm_floor(double x, int line, int col) {
    int64_t t;
    if (x >= 9223372036854775808.0 || x < -9223372036854775808.0) cmm_fail(1, "integer overflow", line, col, 0, NULL, NULL);
    t = (int64_t)x;
    if ((double)t > x) t -= 1;
    return t;
}

//@ cmm_ceil
static int64_t cmm_ceil(double x, int line, int col) {
    int64_t t;
    if (x >= 9223372036854775808.0 || x < -9223372036854775808.0) cmm_fail(1, "integer overflow", line, col, 0, NULL, NULL);
    t = (int64_t)x;
    if ((double)t < x) t += 1;
    return t;
}

//@ cmm_sqrt
static double cmm_sqrt(double x, int line, int col) {
    if (x < 0) cmm_fail_arg("sqrt", "cannot take the square root of a negative number", line, col);
    return sqrt(x);
}

//@ cmm_ipow
static int64_t cmm_ipow(int64_t base, int64_t e, int line, int col) {
    int64_t r = 1, b = base;
    if (e < 0) cmm_fail_arg("pow", "integer exponent must not be negative (use floats for fractions)", line, col);
    while (e > 0) {
        if (e & 1) r = cmm_mul(r, b, line, col);
        e >>= 1;
        if (e) b = cmm_mul(b, b, line, col);
    }
    return r;
}

//@ cmm_fpow
static double cmm_fpow(double b, double e, int line, int col) {
    double r = pow(b, e);
    if (r != r) cmm_fail_arg("pow", "the result is not a real number", line, col);
    if (r > DBL_MAX || r < -DBL_MAX) {
        if (b == 0.0) cmm_fail_arg("pow", "the result is not a real number", line, col);
        cmm_fail(4, "float overflow", line, col, 0, NULL, NULL);
    }
    return r;
}

//@ cmm_ord
static int64_t cmm_ord(const CmmStr *s, int line, int col) {
    uint32_t cp[1];
    if (s->nchars != 1) {
        char r[96];
        snprintf(r, sizeof r, "expected exactly one character, got %" PRId64, s->nchars);
        cmm_fail_arg("ord", r, line, col);
    }
    cmm_utf8_decode(s->s, s->len, cp);
    return (int64_t)cp[0];
}

//@ cmm_chr
static CmmStr *cmm_chr(int64_t n, int line, int col) {
    char b[4];
    int len;
    CmmStr *s;
    if (n < 0 || n > 0x10FFFF || (n >= 0xD800 && n <= 0xDFFF)) {
        char r[96];
        snprintf(r, sizeof r, "%" PRId64 " is not a valid character code", n);
        cmm_fail_arg("chr", r, line, col);
    }
    if (n < 0x80) return cmm_ascii_str((int)n);
    if (n < 0x800) { b[0] = (char)(0xC0 | (n >> 6)); b[1] = (char)(0x80 | (n & 0x3F)); len = 2; }
    else if (n < 0x10000) { b[0] = (char)(0xE0 | (n >> 12)); b[1] = (char)(0x80 | ((n >> 6) & 0x3F)); b[2] = (char)(0x80 | (n & 0x3F)); len = 3; }
    else { b[0] = (char)(0xF0 | (n >> 18)); b[1] = (char)(0x80 | ((n >> 12) & 0x3F)); b[2] = (char)(0x80 | ((n >> 6) & 0x3F)); b[3] = (char)(0x80 | (n & 0x3F)); len = 4; }
    s = cmm_str_alloc(len);
    memcpy((char *)(s + 1), b, (size_t)len);
    s->nchars = 1;
    return s;
}

//@ cmm_utf8_valid
/* Strict UTF-8 validation (same rules as Python's decoder). */
static bool cmm_utf8_valid(const char *p, int64_t n) {
    int64_t i = 0;
    while (i < n) {
        unsigned char c = (unsigned char)p[i];
        uint32_t cp, min;
        int len, j;
        if (c < 0x80) { i++; continue; }
        if (c >= 0xC2 && c <= 0xDF) { len = 2; cp = c & 0x1F; min = 0x80; }
        else if (c >= 0xE0 && c <= 0xEF) { len = 3; cp = c & 0x0F; min = 0x800; }
        else if (c >= 0xF0 && c <= 0xF4) { len = 4; cp = c & 0x07; min = 0x10000; }
        else return false;
        if (i + len > n) return false;
        for (j = 1; j < len; j++) {
            unsigned char d = (unsigned char)p[i + j];
            if ((d & 0xC0) != 0x80) return false;
            cp = (cp << 6) | (d & 0x3F);
        }
        if (cp < min || cp > 0x10FFFF || (cp >= 0xD800 && cp <= 0xDFFF)) return false;
        i += len;
    }
    return true;
}

//@ cmm_input
/* input(): one line of stdin without its line ending. */
static CmmStr *cmm_input(int line, int col) {
    CmmBuf b = {NULL, 0, 0};
    int c;
    bool any = false;
    int64_t n;
    CmmStr *s;
    while ((c = getchar()) != EOF) {
        char ch = (char)c;
        any = true;
        cmm_buf_put(&b, &ch, 1);
        if (c == '\n') break;
    }
    if (!any) cmm_fail(8, "end of input", line, col, 0, NULL, NULL);
    if (!cmm_utf8_valid(b.p, b.len)) cmm_fail(11, "standard input is not valid UTF-8", line, col, 0, NULL, NULL);
    n = b.len;
    if (n > 0 && b.p[n - 1] == '\n') n--;
    if (n > 0 && b.p[n - 1] == '\r') n--;
    s = cmm_str_from(b.p, n);
    free(b.p);
    return s;
}

//@ cmm_input_prompt
static CmmStr *cmm_input_prompt(const CmmStr *prompt, int line, int col) {
    fwrite(prompt->s, 1, (size_t)prompt->len, stdout);
    fflush(stdout);
    return cmm_input(line, col);
}

//@ cmm_fail_convert
static void cmm_fail_convert(int code, const CmmStr *s, const char *to, int line, int col) {
    CmmBuf b = {NULL, 0, 0};
    char *text = (char *)cmm_alloc((size_t)s->len + 1);
    const char *k[1] = {"text"};
    const char *v[1];
    memcpy(text, s->s, (size_t)s->len);
    text[s->len] = '\0';
    cmm_buf_cstr(&b, "cannot convert '");
    cmm_buf_cstr(&b, text);
    cmm_buf_cstr(&b, "' to ");
    cmm_buf_cstr(&b, to);
    v[0] = text;
    cmm_fail(code, b.p, line, col, 1, k, v);
}

//@ cmm_parse_int
static int64_t cmm_parse_int(const CmmStr *s, int line, int col) {
    const char *p = s->s;
    int64_t a = 0, b = s->len, i;
    bool neg = false;
    uint64_t v = 0, lim;
    while (a < b && (p[a] == ' ' || p[a] == '\t')) a++;
    while (b > a && (p[b - 1] == ' ' || p[b - 1] == '\t')) b--;
    if (b > a && p[b - 1] == '\n') b--;   /* Python's '$' also matches before a final newline */
    if (a < b && (p[a] == '+' || p[a] == '-')) { neg = p[a] == '-'; a++; }
    if (a >= b) { cmm_fail_convert(9, s, "int", line, col); return 0; }
    lim = neg ? (uint64_t)INT64_MAX + 1u : (uint64_t)INT64_MAX;
    for (i = a; i < b; i++) {
        uint64_t d;
        if (p[i] < '0' || p[i] > '9') { cmm_fail_convert(9, s, "int", line, col); return 0; }
        d = (uint64_t)(p[i] - '0');
        if (v > (lim - d) / 10) { cmm_fail_convert(9, s, "int", line, col); return 0; }
        v = v * 10 + d;
    }
    if (neg) return v == (uint64_t)INT64_MAX + 1u ? INT64_MIN : -(int64_t)v;
    return (int64_t)v;
}

//@ cmm_parse_float
static double cmm_parse_float(const CmmStr *s, int line, int col) {
    const char *p = s->s;
    int64_t a = 0, b = s->len, i, j;
    char *body;
    double val;
    while (a < b && (p[a] == ' ' || p[a] == '\t')) a++;
    while (b > a && (p[b - 1] == ' ' || p[b - 1] == '\t')) b--;
    for (i = a; i < b; i++) {
        char c0 = p[i], c1 = i + 1 < b ? p[i + 1] : '\0', c2 = i + 2 < b ? p[i + 2] : '\0';
        c0 = (char)(c0 >= 'A' && c0 <= 'Z' ? c0 + 32 : c0);
        c1 = (char)(c1 >= 'A' && c1 <= 'Z' ? c1 + 32 : c1);
        c2 = (char)(c2 >= 'A' && c2 <= 'Z' ? c2 + 32 : c2);
        if (p[i] == '_' || (c0 == 'i' && c1 == 'n' && c2 == 'f') || (c0 == 'n' && c1 == 'a' && c2 == 'n') ||
            (c0 == '0' && c1 == 'x')) {
            cmm_fail_convert(10, s, "float", line, col);
            return 0.0;
        }
    }
    if (b > a && p[b - 1] == '\n') b--;
    i = a;
    if (i < b && (p[i] == '+' || p[i] == '-')) i++;
    j = i;
    while (i < b && p[i] >= '0' && p[i] <= '9') i++;
    if (i == j) { cmm_fail_convert(10, s, "float", line, col); return 0.0; }
    if (i < b && p[i] == '.') {
        i++;
        j = i;
        while (i < b && p[i] >= '0' && p[i] <= '9') i++;
        if (i == j) { cmm_fail_convert(10, s, "float", line, col); return 0.0; }
    }
    if (i < b && (p[i] == 'e' || p[i] == 'E')) {
        i++;
        if (i < b && (p[i] == '+' || p[i] == '-')) i++;
        j = i;
        while (i < b && p[i] >= '0' && p[i] <= '9') i++;
        if (i == j) { cmm_fail_convert(10, s, "float", line, col); return 0.0; }
    }
    if (i != b) { cmm_fail_convert(10, s, "float", line, col); return 0.0; }
    body = (char *)cmm_alloc((size_t)(b - a) + 1);
    memcpy(body, p + a, (size_t)(b - a));
    body[b - a] = '\0';
    val = strtod(body, NULL);
    free(body);
    if (val > DBL_MAX || val < -DBL_MAX) { cmm_fail_convert(10, s, "float", line, col); return 0.0; }
    return val;
}

//@ cmm_depth
static int cmm_depth = 1;

//@ cmm_enter
/* Call depth check (R007).  Always returns true; callers test it so that C
   compilers do not warn about programs that recurse without end. */
static bool cmm_enter(int line, int col) {
    if (cmm_depth >= 1000) {
        const char *k[1] = {"limit"};
        const char *v[1] = {"1000"};
        cmm_fail(7, "call depth limit exceeded (1000)", line, col, 1, k, v);
    }
    cmm_depth++;
    return true;
}

//@ cmm_hash
static uint64_t cmm_hash(CmmVal v, const CmmType *t) {
    uint64_t h;
    if (t->kind == CMM_K_STRING) {
        const CmmStr *s = (const CmmStr *)v.p;
        int64_t i;
        h = 1469598103934665603ULL;
        for (i = 0; i < s->len; i++) { h ^= (unsigned char)s->s[i]; h *= 1099511628211ULL; }
    } else if (t->kind == CMM_K_BOOL) {
        h = v.b ? 1u : 2u;
    } else {
        h = (uint64_t)v.i;
    }
    h ^= h >> 33; h *= 0xff51afd7ed558ccdULL;
    h ^= h >> 33; h *= 0xc4ceb9fe1a85ec53ULL;
    h ^= h >> 33;
    return h;
}

//@ cmm_val_eq
static bool cmm_val_eq(CmmVal a, CmmVal b, const CmmType *t) {
    switch (t->kind) {
    case CMM_K_INT: return a.i == b.i;
    case CMM_K_FLOAT: return a.f == b.f;
    case CMM_K_BOOL: return a.b == b.b;
    case CMM_K_STRING: return cmm_str_eq((const CmmStr *)a.p, (const CmmStr *)b.p);
    default: return a.p == b.p;
    }
}

//@ cmm_val_cmp
static int cmm_val_cmp(CmmVal a, CmmVal b, const CmmType *t) {
    switch (t->kind) {
    case CMM_K_INT: return (a.i > b.i) - (a.i < b.i);
    case CMM_K_FLOAT: return (a.f > b.f) - (a.f < b.f);
    case CMM_K_BOOL: return (int)a.b - (int)b.b;
    default: return cmm_str_cmp((const CmmStr *)a.p, (const CmmStr *)b.p);
    }
}

//@ cmm_seq_new
static CmmSeq *cmm_seq_new(const CmmType *t, int64_t cap) {
    CmmSeq *s = (CmmSeq *)cmm_alloc(sizeof(CmmSeq));
    s->h.rc = 1;
    s->h.t = t;
    s->len = 0;
    s->head = 0;
    s->cap = cap > 0 ? cap : 0;
    s->a = (CmmVal *)cmm_alloc(sizeof(CmmVal) * (size_t)(cap > 0 ? cap : 1));
    return s;
}

//@ cmm_seq_reserve
/* Make room for one more element at the end. */
static void cmm_seq_reserve(CmmSeq *s) {
    if (s->head + s->len < s->cap) return;
    if (s->head > 0 && s->head >= s->len) {
        memmove(s->a, s->a + s->head, sizeof(CmmVal) * (size_t)s->len);
        s->head = 0;
        return;
    }
    s->cap = s->cap < 4 ? 4 : s->cap * 2;
    s->a = (CmmVal *)cmm_grow(s->a, sizeof(CmmVal) * (size_t)s->cap);
}

//@ cmm_seq_get
static CmmVal cmm_seq_get(const CmmSeq *s, int64_t i, int line, int col) {
    if (i < 0 || i >= s->len) cmm_fail_index(i, s->len, cmm_kind_name(s->h.t), line, col);
    return s->a[s->head + i];
}

//@ cmm_seq_slot
static CmmVal *cmm_seq_slot(CmmSeq *s, int64_t i, int line, int col) {
    if (i < 0 || i >= s->len) cmm_fail_index(i, s->len, cmm_kind_name(s->h.t), line, col);
    return &s->a[s->head + i];
}

//@ cmm_seq_set
static void cmm_seq_set(CmmSeq *s, int64_t i, CmmVal v, int line, int col) {
    const CmmType *et = s->h.t->elem;
    if (i < 0 || i >= s->len) cmm_fail_index(i, s->len, cmm_kind_name(s->h.t), line, col);
    cmm_val_retain(v, et);
    cmm_val_release(s->a[s->head + i], et);
    s->a[s->head + i] = v;
}

//@ cmm_seq_push
static void cmm_seq_push(CmmSeq *s, CmmVal v, int line, int col) {
    if (s->len + 1 > CMM_MAX_SIZE) cmm_fail_size(line, col);
    cmm_seq_reserve(s);
    s->a[s->head + s->len++] = cmm_val_retain(v, s->h.t->elem);
}

//@ cmm_seq_pop
static CmmVal cmm_seq_pop(CmmSeq *s, int line, int col) {
    if (s->len == 0) cmm_fail_empty("pop", s->h.t, line, col);
    s->len--;
    return s->a[s->head + s->len];
}

//@ cmm_seq_peek
static CmmVal cmm_seq_peek(const CmmSeq *s, int line, int col) {
    if (s->len == 0) cmm_fail_empty("peek", s->h.t, line, col);
    return s->h.t->kind == CMM_K_QUEUE ? s->a[s->head] : s->a[s->head + s->len - 1];
}

//@ cmm_seq_dequeue
static CmmVal cmm_seq_dequeue(CmmSeq *s, int line, int col) {
    CmmVal v;
    if (s->len == 0) cmm_fail_empty("dequeue", s->h.t, line, col);
    v = s->a[s->head];
    s->head++;
    s->len--;
    if (s->len == 0) s->head = 0;
    return v;
}

//@ cmm_seq_insert
static void cmm_seq_insert(CmmSeq *s, int64_t i, CmmVal v, int line, int col) {
    if (i < 0 || i > s->len) cmm_fail_index(i, s->len, cmm_kind_name(s->h.t), line, col);
    if (s->len + 1 > CMM_MAX_SIZE) cmm_fail_size(line, col);
    cmm_seq_reserve(s);
    memmove(s->a + s->head + i + 1, s->a + s->head + i, sizeof(CmmVal) * (size_t)(s->len - i));
    s->a[s->head + i] = cmm_val_retain(v, s->h.t->elem);
    s->len++;
}

//@ cmm_seq_remove_at
static CmmVal cmm_seq_remove_at(CmmSeq *s, int64_t i, int line, int col) {
    CmmVal v;
    if (i < 0 || i >= s->len) cmm_fail_index(i, s->len, cmm_kind_name(s->h.t), line, col);
    v = s->a[s->head + i];
    memmove(s->a + s->head + i, s->a + s->head + i + 1, sizeof(CmmVal) * (size_t)(s->len - i - 1));
    s->len--;
    return v;
}

//@ cmm_seq_clear
static void cmm_seq_clear(CmmSeq *s) {
    int64_t i;
    if (cmm_is_heap(s->h.t->elem)) {
        for (i = 0; i < s->len; i++) cmm_release(s->a[s->head + i].p);
    }
    s->len = 0;
    s->head = 0;
}

//@ cmm_seq_index_of
static int64_t cmm_seq_index_of(const CmmSeq *s, CmmVal v) {
    int64_t i;
    for (i = 0; i < s->len; i++) {
        if (cmm_val_eq(s->a[s->head + i], v, s->h.t->elem)) return i;
    }
    return -1;
}

//@ cmm_seq_reverse
static void cmm_seq_reverse(CmmSeq *s) {
    int64_t i = s->head, j = s->head + s->len - 1;
    while (i < j) {
        CmmVal t = s->a[i];
        s->a[i] = s->a[j];
        s->a[j] = t;
        i++;
        j--;
    }
}

//@ cmm_msort
/* Stable merge sort (same order as Python's sorted()). */
static void cmm_msort(CmmVal *a, CmmVal *tmp, int64_t n, const CmmType *t) {
    int64_t mid, i, j, k;
    if (n < 2) return;
    if (n <= 16) {
        for (i = 1; i < n; i++) {
            CmmVal x = a[i];
            j = i;
            while (j > 0 && cmm_val_cmp(a[j - 1], x, t) > 0) { a[j] = a[j - 1]; j--; }
            a[j] = x;
        }
        return;
    }
    mid = n / 2;
    cmm_msort(a, tmp, mid, t);
    cmm_msort(a + mid, tmp, n - mid, t);
    if (cmm_val_cmp(a[mid - 1], a[mid], t) <= 0) return;
    memcpy(tmp, a, sizeof(CmmVal) * (size_t)mid);
    i = 0; j = mid; k = 0;
    while (i < mid && j < n) {
        if (cmm_val_cmp(a[j], tmp[i], t) < 0) a[k++] = a[j++];
        else a[k++] = tmp[i++];
    }
    while (i < mid) a[k++] = tmp[i++];
}

//@ cmm_seq_sort
static void cmm_seq_sort(CmmSeq *s) {
    CmmVal *tmp;
    if (s->len < 2) return;
    tmp = (CmmVal *)cmm_alloc(sizeof(CmmVal) * (size_t)(s->len / 2 + 1));
    cmm_msort(s->a + s->head, tmp, s->len, s->h.t->elem);
    free(tmp);
}

//@ cmm_seq_array
/* array<T>(n, fill) */
static CmmSeq *cmm_seq_array(const CmmType *t, int64_t n, CmmVal fill, int line, int col) {
    CmmSeq *s;
    int64_t i;
    if (n < 0) {
        char msg[96], a[32];
        const char *k[1] = {"size"};
        const char *v[1];
        snprintf(msg, sizeof msg, "array size must not be negative (got %" PRId64 ")", n);
        snprintf(a, sizeof a, "%" PRId64, n);
        v[0] = a;
        cmm_fail(14, msg, line, col, 1, k, v);
    }
    if (n > CMM_MAX_SIZE) cmm_fail_size(line, col);
    s = cmm_seq_new(t, n);
    for (i = 0; i < n; i++) s->a[i] = cmm_val_retain(fill, t->elem);
    s->len = n;
    return s;
}

//@ cmm_seq_lit
/* Array literal */
static CmmSeq *cmm_seq_lit(const CmmType *t, int64_t n, const CmmVal *vals) {
    CmmSeq *s = cmm_seq_new(t, n);
    int64_t i;
    for (i = 0; i < n; i++) s->a[i] = cmm_val_retain(vals[i], t->elem);
    s->len = n;
    return s;
}

//@ cmm_rec_new
static CmmRec *cmm_rec_new(const CmmType *t, const CmmVal *vals) {
    CmmRec *r = (CmmRec *)cmm_alloc(sizeof(CmmRec) + sizeof(CmmVal) * (size_t)(t->nfields > 0 ? t->nfields : 1));
    int i;
    r->h.rc = 1;
    r->h.t = t;
    r->f = (CmmVal *)(r + 1);
    for (i = 0; i < t->nfields; i++) r->f[i] = cmm_val_retain(vals[i], t->ftypes[i]);
    return r;
}

//@ cmm_rec_set
static void cmm_rec_set(CmmRec *r, int i, CmmVal v) {
    const CmmType *ft = r->h.t->ftypes[i];
    cmm_val_retain(v, ft);
    cmm_val_release(r->f[i], ft);
    r->f[i] = v;
}

//@ cmm_map_new
static CmmMap *cmm_map_new(const CmmType *t) {
    CmmMap *m = (CmmMap *)cmm_alloc(sizeof(CmmMap));
    m->h.rc = 1;
    m->h.t = t;
    m->len = 0;
    m->n = 0;
    m->cap = 0;
    m->icap = 0;
    m->e = NULL;
    m->idx = NULL;
    return m;
}

//@ cmm_clone
/* Copy of a collection or struct (elements are shared, copy-on-write). */
static void *cmm_clone(void *o) {
    const CmmType *t = ((CmmHdr *)o)->t;
    int64_t i;
    switch (t->kind) {
    case CMM_K_ARRAY: case CMM_K_LIST: case CMM_K_STACK: case CMM_K_QUEUE: {
        CmmSeq *s = (CmmSeq *)o;
        CmmSeq *c = cmm_seq_new(t, s->len);
        if (s->len > 0) memcpy(c->a, s->a + s->head, sizeof(CmmVal) * (size_t)s->len);
        c->len = s->len;
        if (cmm_is_heap(t->elem)) {
            for (i = 0; i < c->len; i++) cmm_retain(c->a[i].p);
        }
        return c;
    }
    case CMM_K_SET: case CMM_K_MAP: {
        CmmMap *m = (CmmMap *)o;
        CmmMap *c = (CmmMap *)cmm_alloc(sizeof(CmmMap));
        bool hk = cmm_is_heap(t->key);
        bool hv = t->kind == CMM_K_MAP && cmm_is_heap(t->elem);
        *c = *m;
        c->h.rc = 1;
        c->e = (CmmEnt *)cmm_alloc(sizeof(CmmEnt) * (size_t)(m->cap > 0 ? m->cap : 1));
        c->idx = (int64_t *)cmm_alloc(sizeof(int64_t) * (size_t)(m->icap > 0 ? m->icap : 1));
        if (m->n > 0) memcpy(c->e, m->e, sizeof(CmmEnt) * (size_t)m->n);
        if (m->icap > 0) memcpy(c->idx, m->idx, sizeof(int64_t) * (size_t)m->icap);
        for (i = 0; i < c->n; i++) {
            if (!c->e[i].live) continue;
            if (hk) cmm_retain(c->e[i].k.p);
            if (hv) cmm_retain(c->e[i].v.p);
        }
        return c;
    }
    case CMM_K_STRUCT: {
        CmmRec *r = (CmmRec *)o;
        CmmRec *c = (CmmRec *)cmm_alloc(sizeof(CmmRec) + sizeof(CmmVal) * (size_t)(t->nfields > 0 ? t->nfields : 1));
        c->h.rc = 1;
        c->h.t = t;
        c->f = (CmmVal *)(c + 1);
        for (i = 0; i < t->nfields; i++) c->f[i] = cmm_val_retain(r->f[i], t->ftypes[i]);
        return c;
    }
    default:
        return cmm_retain(o);
    }
}

//@ cmm_unique
/* Make a shared value private before changing it (copy-on-write). */
static void *cmm_unique(void *o) {
    CmmHdr *h = (CmmHdr *)o;
    void *c;
    if (h->rc == 1) return o;
    c = cmm_clone(o);
    h->rc--;
    return c;
}

//@ cmm_unique_slot
/* Make the value stored in a collection slot private and return it. */
static void *cmm_unique_slot(CmmVal *slot) {
    slot->p = cmm_unique(slot->p);
    return slot->p;
}

//@ cmm_map_find
static int64_t cmm_map_find(const CmmMap *m, CmmVal k, uint64_t h) {
    uint64_t mask, j;
    if (m->icap == 0) return -1;
    mask = (uint64_t)m->icap - 1;
    for (j = h & mask;; j = (j + 1) & mask) {
        int64_t x = m->idx[j];
        if (x == -1) return -1;
        if (x >= 0 && m->e[x].hash == h && cmm_val_eq(m->e[x].k, k, m->h.t->key)) return x;
    }
}

//@ cmm_map_rebuild
/* Drop removed entries, resize the entry array and rebuild the index. */
static void cmm_map_rebuild(CmmMap *m, int64_t newcap) {
    int64_t i, j = 0;
    uint64_t mask;
    CmmEnt *e = (CmmEnt *)cmm_alloc(sizeof(CmmEnt) * (size_t)newcap);
    for (i = 0; i < m->n; i++) if (m->e[i].live) e[j++] = m->e[i];
    free(m->e);
    m->e = e;
    m->n = j;
    m->cap = newcap;
    free(m->idx);
    m->icap = 8;
    while (m->icap < newcap * 2) m->icap *= 2;
    m->idx = (int64_t *)cmm_alloc(sizeof(int64_t) * (size_t)m->icap);
    for (i = 0; i < m->icap; i++) m->idx[i] = -1;
    mask = (uint64_t)m->icap - 1;
    for (i = 0; i < m->n; i++) {
        uint64_t s = m->e[i].hash & mask;
        while (m->idx[s] != -1) s = (s + 1) & mask;
        m->idx[s] = i;
    }
}

//@ cmm_map_insert
/* Append a new entry (the key is not present); k and v are already owned. */
static void cmm_map_insert(CmmMap *m, CmmVal k, CmmVal v, uint64_t h) {
    uint64_t mask, s;
    if (m->n == m->cap) cmm_map_rebuild(m, m->len * 2 > 8 ? m->len * 2 : 8);
    m->e[m->n].k = k;
    m->e[m->n].v = v;
    m->e[m->n].hash = h;
    m->e[m->n].live = true;
    mask = (uint64_t)m->icap - 1;
    for (s = h & mask; m->idx[s] >= 0; s = (s + 1) & mask) {}
    m->idx[s] = m->n;
    m->n++;
    m->len++;
}

//@ cmm_fail_key
static void cmm_fail_key(const CmmMap *m, CmmVal k, int line, int col) {
    CmmBuf r = {NULL, 0, 0}, msg = {NULL, 0, 0};
    const CmmType *kt = m->h.t->key;
    bool is_map = m->h.t->kind == CMM_K_MAP;
    const char *dk[2] = {"key", "kind"};
    const char *dv[2];
    char tmp[32];
    if (kt->kind == CMM_K_STRING) {
        const CmmStr *s = (const CmmStr *)k.p;
        int64_t i;
        cmm_buf_put(&r, "\"", 1);
        for (i = 0; i < s->len; i++) {
            if (s->s[i] == '\\') cmm_buf_put(&r, "\\\\", 2);
            else if (s->s[i] == '"') cmm_buf_put(&r, "\\\"", 2);
            else cmm_buf_put(&r, s->s + i, 1);
        }
        cmm_buf_put(&r, "\"", 1);
    } else if (kt->kind == CMM_K_BOOL) {
        cmm_buf_cstr(&r, k.b ? "true" : "false");
    } else {
        snprintf(tmp, sizeof tmp, "%" PRId64, k.i);
        cmm_buf_cstr(&r, tmp);
    }
    cmm_buf_cstr(&msg, is_map ? "key " : "value ");
    cmm_buf_cstr(&msg, r.p);
    cmm_buf_cstr(&msg, is_map ? " not found in map" : " not found in set");
    dv[0] = r.p;
    dv[1] = is_map ? "map" : "set";
    cmm_fail(15, msg.p, line, col, 2, dk, dv);
}

//@ cmm_map_get
static CmmVal cmm_map_get(const CmmMap *m, CmmVal k, int line, int col) {
    int64_t x = cmm_map_find(m, k, cmm_hash(k, m->h.t->key));
    if (x < 0) { cmm_fail_key(m, k, line, col); return k; }
    return m->e[x].v;
}

//@ cmm_map_slot
static CmmVal *cmm_map_slot(CmmMap *m, CmmVal k, int line, int col) {
    int64_t x = cmm_map_find(m, k, cmm_hash(k, m->h.t->key));
    if (x < 0) { cmm_fail_key(m, k, line, col); return NULL; }
    return &m->e[x].v;
}

//@ cmm_map_get_or
static CmmVal cmm_map_get_or(const CmmMap *m, CmmVal k, CmmVal d) {
    int64_t x = cmm_map_find(m, k, cmm_hash(k, m->h.t->key));
    return x < 0 ? d : m->e[x].v;
}

//@ cmm_map_contains
static bool cmm_map_contains(const CmmMap *m, CmmVal k) {
    return cmm_map_find(m, k, cmm_hash(k, m->h.t->key)) >= 0;
}

//@ cmm_map_put
static void cmm_map_put(CmmMap *m, CmmVal k, CmmVal v, int line, int col) {
    const CmmType *t = m->h.t;
    uint64_t h = cmm_hash(k, t->key);
    int64_t x = cmm_map_find(m, k, h);
    if (x >= 0) {
        cmm_val_retain(v, t->elem);
        cmm_val_release(m->e[x].v, t->elem);
        m->e[x].v = v;
        return;
    }
    if (m->len >= CMM_MAX_SIZE) cmm_fail_size(line, col);
    cmm_map_insert(m, cmm_val_retain(k, t->key), cmm_val_retain(v, t->elem), h);
}

//@ cmm_set_add
static void cmm_set_add(CmmMap *m, CmmVal k, int line, int col) {
    uint64_t h = cmm_hash(k, m->h.t->key);
    if (cmm_map_find(m, k, h) >= 0) return;
    if (m->len >= CMM_MAX_SIZE) cmm_fail_size(line, col);
    cmm_map_insert(m, cmm_val_retain(k, m->h.t->key), cmm_vi(0), h);
}

//@ cmm_map_unlink
/* Remove entry x: the key is released, the value is handed to the caller. */
static CmmVal cmm_map_unlink(CmmMap *m, int64_t x) {
    uint64_t mask = (uint64_t)m->icap - 1, s = m->e[x].hash & mask;
    while (m->idx[s] != x) s = (s + 1) & mask;
    m->idx[s] = -2;
    cmm_val_release(m->e[x].k, m->h.t->key);
    m->e[x].live = false;
    m->len--;
    return m->e[x].v;
}

//@ cmm_map_remove
static CmmVal cmm_map_remove(CmmMap *m, CmmVal k, int line, int col) {
    int64_t x = cmm_map_find(m, k, cmm_hash(k, m->h.t->key));
    if (x < 0) { cmm_fail_key(m, k, line, col); return k; }
    return cmm_map_unlink(m, x);
}

//@ cmm_set_remove
static void cmm_set_remove(CmmMap *m, CmmVal k, int line, int col) {
    int64_t x = cmm_map_find(m, k, cmm_hash(k, m->h.t->key));
    if (x < 0) { cmm_fail_key(m, k, line, col); return; }
    cmm_map_unlink(m, x);
}

//@ cmm_map_clear
static void cmm_map_clear(CmmMap *m) {
    int64_t i;
    bool hv = m->h.t->kind == CMM_K_MAP;
    for (i = 0; i < m->n; i++) {
        if (!m->e[i].live) continue;
        cmm_val_release(m->e[i].k, m->h.t->key);
        if (hv) cmm_val_release(m->e[i].v, m->h.t->elem);
    }
    m->n = 0;
    m->len = 0;
    for (i = 0; i < m->icap; i++) m->idx[i] = -1;
}

//@ cmm_map_keys
static CmmSeq *cmm_map_keys(const CmmMap *m, const CmmType *lt) {
    CmmSeq *s = cmm_seq_new(lt, m->len);
    int64_t i;
    for (i = 0; i < m->n; i++) {
        if (m->e[i].live) s->a[s->len++] = cmm_val_retain(m->e[i].k, lt->elem);
    }
    return s;
}

//@ cmm_map_values
static CmmSeq *cmm_map_values(const CmmMap *m, const CmmType *lt) {
    CmmSeq *s = cmm_seq_new(lt, m->len);
    int64_t i;
    for (i = 0; i < m->n; i++) {
        if (m->e[i].live) s->a[s->len++] = cmm_val_retain(m->e[i].v, lt->elem);
    }
    return s;
}
"""


@functools.lru_cache(maxsize=1)
def _unicode_tables() -> str:
    """Boundary tables for regex \\w and \\d, built from this Python's own
    Unicode data so the C textwrap port matches textwrap exactly."""
    def boundaries(pred) -> list[int]:
        out, prev = [], False
        for c in range(0x110000):
            cur = False if 0xD800 <= c <= 0xDFFF else pred(chr(c))
            if cur != prev:
                out.append(c)
                prev = cur
        return out

    def table(name: str, values: list[int]) -> str:
        rows = [", ".join(f"0x{v:X}" for v in values[i:i + 12]) for i in range(0, len(values), 12)]
        return (f"static const uint32_t {name}[] = {{\n    " + ",\n    ".join(rows) + "\n};")

    word = boundaries(lambda ch: re.match(r"\w", ch) is not None)
    digit = boundaries(lambda ch: re.match(r"\d", ch) is not None)
    return "\n".join([f"#define CMM_TW_NWORD {len(word)}", table("cmm_tw_word", word),
                      f"#define CMM_TW_NDIGIT {len(digit)}", table("cmm_tw_digit", digit)])



@functools.lru_cache(maxsize=1)
def _case_tables() -> str:
    """Case mapping tables built from this Python's str.upper()/str.lower()."""
    def table(name: str, values: list[int]) -> str:
        if not values:
            values = [0]
        rows = [", ".join(f"0x{v:X}" for v in values[i:i + 12]) for i in range(0, len(values), 12)]
        return f"static const uint32_t {name}[] = {{\n    " + ",\n    ".join(rows) + "\n};"

    out: list[str] = []
    for tag, fn in (("UP", str.upper), ("LO", str.lower)):
        singles: list[tuple[int, int]] = []
        multi: list[int] = []
        for c in range(0x110000):
            if 0xD800 <= c <= 0xDFFF:
                continue
            ch = chr(c)
            m = fn(ch)
            if m == ch:
                continue
            if len(m) == 1:
                singles.append((c, ord(m) - c))
            else:
                multi.extend([c] + [ord(x) for x in m] + [0] * (3 - len(m)))
        runs: list[int] = []
        i = 0
        while i < len(singles):
            c, d = singles[i]
            best = (1, 1)
            for stride in (1, 2):
                n = 1
                while i + n < len(singles) and singles[i + n][0] == c + n * stride and singles[i + n][1] == d:
                    n += 1
                if n > best[0]:
                    best = (n, stride)
            runs.extend([c, best[0], best[1], d & 0xFFFFFFFF])
            i += best[0]
        low = tag.lower()
        out += [f"#define CMM_{tag}_NRUNS {len(runs) // 4}", table(f"cmm_{low}_runs", runs),
                f"#define CMM_{tag}_NMULTI {len(multi) // 4}", table(f"cmm_{low}_multi", multi)]

    # Final-sigma context properties, probed from str.lower() itself:
    #   cased (and not case-ignorable): (ch + SIGMA).lower() ends in final sigma
    #   case-ignorable: ("a" + ch + SIGMA) ends in final sigma, but not cased
    def flips(pred) -> list[int]:
        res, prev = [], False
        for c in range(0x110000):
            cur = False if 0xD800 <= c <= 0xDFFF else pred(chr(c))
            if cur != prev:
                res.append(c)
                prev = cur
        return res
    cased = flips(lambda ch: (ch + "Σ").lower()[-1] == "ς")
    ci = flips(lambda ch: ("a" + ch + "Σ").lower()[-1] == "ς"
               and (ch + "Σ").lower()[-1] != "ς")
    out += [f"#define CMM_CASED_N {len(cased)}", table("cmm_cased_tab", cased),
            f"#define CMM_CI_N {len(ci)}", table("cmm_ci_tab", ci)]
    return "\n".join(out)


class _Snippet:
    __slots__ = ("name", "provides", "code", "deps")

    def __init__(self, name: str, provides: list[str], code: str) -> None:
        self.name = name
        self.provides = provides
        self.code = code
        self.deps: set[str] = set()


def _parse_runtime() -> tuple[list[_Snippet], dict[str, _Snippet]]:
    snippets: list[_Snippet] = []
    current: _Snippet | None = None
    body: list[str] = []
    for line in RUNTIME_SOURCE.splitlines():
        if line.startswith("//@ "):
            if current is not None:
                current.code = "\n".join(body).strip("\n") + "\n"
                snippets.append(current)
            parts = line[4:].split()
            name = parts[0]
            provides = [name] + (parts[2:] if len(parts) > 1 and parts[1] == "provides" else [])
            current = _Snippet(name, provides, "")
            body = []
        else:
            body.append(line)
    if current is not None:
        current.code = "\n".join(body).strip("\n") + "\n"
        snippets.append(current)

    owner: dict[str, _Snippet] = {}
    for sn in snippets:
        for ident in sn.provides:
            owner[ident] = sn
    ident_re = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\b")
    for sn in snippets:
        for ident in set(ident_re.findall(sn.code)):
            dep = owner.get(ident)
            if dep is not None and dep is not sn:
                sn.deps.add(dep.name)
    return snippets, owner


_SNIPPETS, _OWNER = _parse_runtime()
_ORDER = {sn.name: i for i, sn in enumerate(_SNIPPETS)}
_BY_NAME = {sn.name: sn for sn in _SNIPPETS}

# Identifiers the generated diagnostic data provides (emitted by the code
# generator, not by this library).
DIAGNOSTIC_DATA_IDENTIFIERS = {
    "cmm_source_path", "cmm_source_lines", "CMM_NUM_SOURCE_LINES",
    "cmm_expl_what", "cmm_expl_fix", "cmm_expl_example",
    "cmm_expl_what_mode", "cmm_expl_fix_mode", "cmm_expl_variants",
}


def runtime_closure(used: set[str]) -> list[str]:
    """Return the snippet names needed for `used`, in library order."""
    seen: set[str] = set()
    stack = [_OWNER[u].name if u in _OWNER else u for u in used]
    while stack:
        name = stack.pop()
        if name in seen:
            continue
        if name not in _BY_NAME:
            raise KeyError(f"unknown C runtime snippet '{name}'")
        seen.add(name)
        stack.extend(_BY_NAME[name].deps)
    names = sorted(seen, key=lambda n: _ORDER[n])
    return _topo(names)


def _topo(names: list[str]) -> list[str]:
    """Order snippets so every dependency comes first (stable w.r.t. library
    order).  The few mutually recursive snippets get prototypes instead."""
    result: list[str] = []
    state: dict[str, int] = {}

    def visit(n: str) -> None:
        st = state.get(n, 0)
        if st == 2 or st == 1:
            return
        state[n] = 1
        for d in sorted(_BY_NAME[n].deps, key=lambda x: _ORDER[x]):
            if d in names_set:
                visit(d)
        state[n] = 2
        result.append(n)

    names_set = set(names)
    for n in names:
        visit(n)
    return result


_PROTO_RE = re.compile(r"^(static [^;{=]*?\b(cmm_[a-z0-9_]+)\s*\([^;{]*\))\s*\{", re.M)


def render_runtime(used: set[str]) -> str:
    """C source for the snippets in `used` and their dependencies.

    Function prototypes for every emitted function come first, so snippet
    order never matters for calls (some runtime functions call each other).
    """
    names = runtime_closure(used)
    protos: list[str] = []
    bodies: list[str] = []
    for n in names:
        code = _BY_NAME[n].code
        for m in _PROTO_RE.finditer(code):
            protos.append(m.group(1) + ";")
        if "@@TW_TABLES@@" in code:
            code = code.replace("@@TW_TABLES@@", _unicode_tables())
        if "@@CASE_TABLES@@" in code:
            code = code.replace("@@CASE_TABLES@@", _case_tables())
        bodies.append(code)
    out = []
    # Type definitions (cmm_core) must precede prototypes that mention them.
    if "cmm_core" in names:
        out.append(_BY_NAME["cmm_core"].code)
        bodies = [b for n, b in zip(names, bodies) if n != "cmm_core"]
    if protos:
        out.append("/* C-- runtime: prototypes */\n" + "\n".join(protos) + "\n")
    out.extend(bodies)
    return "\n".join(out)
