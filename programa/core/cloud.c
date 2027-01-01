/* cloud.c - a copy of the book in a private GitHub repository of the owner's own.
 *
 * The key comes from a text file on a USB stick and is never in the package: whoever has the app has no way to anybody's
 * book but with that person's own key. It is kept in the app's folder, and neither logged nor shown.
 *
 * Each version of a file has a number there, the SHA-1 that git reckons from its bytes, so it is known without asking
 * whether the book there is the one here. A book there that this app did not put there itself is never written over: the
 * owner says which of the two it is to be. Nothing is sent to a repository that others can read. */
#include "app.h"
#include "platform/platform.h"
#include "net/net.h"
#include <bearssl.h>

#define HOST "https://api.github.com"
#define FILE_ "automobilis.json"
#define ANSWER_MAX (3u << 20)
#define SETTLE_MS 3000u                               /* after a change: another may follow */
#define RETRY_MS 30000u
#define RETRY_MAX 600000u

enum { NOKEY, OFF, WAIT, OK_, FOUND, BADKEY, NOREPO, NOWRITE, PUBLIC, FAILED, CLOCK };
static const char *const STATE[] = { "nokey", "off", "wait", "ok", "found", "badkey", "norepo", "nowrite", "public", "failed", "clock" };

/* kept in cloud.json; all of it under pl_lock */
static char g_key[256], g_repo[150];
static char g_sha[44];                                /* the version there that this book goes on from; "": not known */
static char g_tried[44];                              /* the last one sent, whether an answer came or not */
static u32 g_on = 1, g_at;                            /* g_at: when the two were last the same */

static volatile int g_state = NOKEY, g_busy, g_again;
static u32 g_gen, g_job;                              /* g_gen: a new one with each change of key, repository or choice; g_job: the one the work at hand began with */
static int g_clock;                                   /* the last answer failed for the unit's clock */
static int g_held, g_seen;                            /* the key was removed here while its stick is in: not read again until that is out */
static char g_found[44];                              /* the version there that the owner is asked about */
static u32 g_f_records, g_f_km, g_f_day; static int g_f_ok;
static int g_new;                                     /* the owner begins an empty book and does not want the one there */
static const char *g_stick = "";                      /* what came of looking at the stick */
static const char *g_server;

static void path_of(char *p, const char *file) { st_fmt(p, 340, "%s\\%s", g_data, file); }

static void keep(void)
{
  char p[340];
  st_buf b;
  sb_init(&b);
  sb_str(&b, "{\"v\":1,\"repo\":"); sb_json(&b, g_repo); sb_str(&b, ",\"key\":"); sb_json(&b, g_key);
  sb_fmt(&b, ",\"on\":%u,\"sha\":\"%s\",\"tried\":\"%s\",\"at\":%u}", g_on, g_sha, g_tried, g_at);
  path_of(p, "cloud.json");
  if (b.failed || pl_write_all(p, b.p, b.len)) pl_log("cloud.json cannot be written");
  sb_free(&b);
}

/* under pl_lock: what the work at hand finds out does not count any more */
static void changed(void) { g_gen++; g_again = 1; }

static void rest(void) { g_state = !g_key[0] ? NOKEY : !g_on ? OFF : WAIT; }

/* ---- bytes ------------------------------------------------------------------------------------------ */
static void git_sha(char out[44], const char *p, u32 n)
{
  br_sha1_context c;
  char head[30];
  u8 d[20];
  u32 k = (u32)st_fmt(head, sizeof head, "blob %u", n);
  br_sha1_init(&c); br_sha1_update(&c, head, k + 1); br_sha1_update(&c, p, n); br_sha1_out(&c, d);
  st_hex(out, d, 20);
}

static void base64(st_buf *b, const u8 *p, u32 n)
{
  static const char A[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
  for (; n; p += 3) {
    char o[4];
    u32 v = (u32)p[0] << 16 | (n > 1 ? (u32)p[1] << 8 : 0) | (n > 2 ? p[2] : 0);
    o[0] = A[v >> 18]; o[1] = A[v >> 12 & 63]; o[2] = n > 1 ? A[v >> 6 & 63] : '='; o[3] = n > 2 ? A[v & 63] : '=';
    sb_add(b, o, 4);
    n = n > 3 ? n - 3 : 0;
  }
}

static void unbase64(st_buf *b, const char *s)
{
  u32 acc = 0, bits = 0;
  for (; *s && *s != '='; s++) {
    u32 v; u8 c;
    if (*s >= 'A' && *s <= 'Z') v = (u32)(*s - 'A'); else if (*s >= 'a' && *s <= 'z') v = (u32)(*s - 'a') + 26;
    else if (st_isdigit(*s)) v = (u32)(*s - '0') + 52; else if (*s == '+') v = 62; else if (*s == '/') v = 63; else continue;
    acc = acc << 6 | v; bits += 6;
    if (bits >= 8) { bits -= 8; c = (u8)(acc >> bits); sb_add(b, &c, 1); }
  }
}

/* ---- asking GitHub ---------------------------------------------------------------------------------- */
static int stopped(void) { return !g_on || !g_key[0] || g_again || g_gen != g_job; }
static int into(void *ctx, const u8 *p, u32 n) { sb_add(ctx, p, n); return ((st_buf *)ctx)->failed; }

/* the HTTP status, 0 if there was no answer; b holds the body of a good one and ends with a 0 byte */
static u32 ask(const char *path, const st_buf *put, st_buf *b)
{
  char url[340], head[300], err[260] = "";
  st_sink s;
  int rc;
  sb_init(b);
  memset(&s, 0, sizeof s);
  g_clock = 0;
  pl_lock();
  if (g_gen != g_job) { pl_unlock(); return 0; }       /* never one repository's answer, or book, for another */
  st_fmt(url, sizeof url, "%s/repos/%s%s", g_server ? g_server : HOST, g_repo, path);
  st_fmt(head, sizeof head, "Authorization: Bearer %s", g_key);
  pl_unlock();
  s.data = into; s.ctx = b; s.max = ANSWER_MAX; s.header = head;
  if (put) { s.put = put->p; s.put_len = put->len; }
  http_background(stopped);
  rc = http_get(url, &s, err, sizeof err);
  memset(head, 0, sizeof head);
  if (!rc) { sb_add(b, "", 1); if (b->failed) { rc = -1; st_copy(err, sizeof err, "Out of memory."); } else b->len--; }
  if (rc) { sb_free(b); sb_init(b); if (s.status < 400) { g_clock = st_find(err, "clock") != 0; pl_log("copy: %s", err); return 0; } }
  pl_log("copy: %s%s: %u", put ? "sent" : "asked", path[0] ? "" : " for the repository", s.status);
  return s.status;
}

static int refused(u32 status) { return status == 401 ? BADKEY : status == 403 || status == 404 ? NOREPO : g_clock ? CLOCK : FAILED; }

/* the book that is there: the one sent last, or one to ask the owner about */
static int compare(const char *mine)
{
  st_buf b, raw;
  js_arena a;
  js_node *r, *o;
  const char *sha;
  char p[340];
  u32 status = ask("/contents/" FILE_, 0, &b);
  int state = FAILED;
  if (status == 404) { sb_free(&b); return -1; }       /* none yet */
  if (status != 200) { sb_free(&b); return refused(status); }
  memset(&a, 0, sizeof a);
  sb_init(&raw);
  r = js_parse(b.p, b.len, &a);
  sha = r ? js_str(r, "sha", "") : "";
  if (st_len(sha) == 40) {
    pl_lock();
    if (g_gen != g_job) state = WAIT;
    else if (!book_empty() && (st_eq(sha, mine) || st_eq(sha, g_tried) || st_eq(sha, g_sha))) { st_copy(g_sha, sizeof g_sha, sha); keep(); state = -2; }
    pl_unlock();
    if (state == FAILED) {
      unbase64(&raw, js_str(r, "content", ""));
      st_copy(g_found, sizeof g_found, sha);
      path_of(p, "book.json.cloud");
      if (!raw.failed && !pl_write_all(p, raw.p ? raw.p : "", raw.len)) {
        js_arena a2;
        js_node *k;
        memset(&a2, 0, sizeof a2);
        sb_add(&raw, "", 1);
        k = raw.failed ? 0 : js_parse(raw.p, raw.len - 1, &a2);
        g_f_ok = k && js_num(k, "v", 0) == 1 && js_get(k, "log"); g_f_records = g_f_km = g_f_day = 0;
        if (g_f_ok) {
          for (o = js_get(k, "log")->child; o; o = o->next) g_f_records++;
          o = js_get(k, "odo");
          for (o = o ? o->child : 0; o; o = o->next) { g_f_km = js_num(o, "km", 0); g_f_day = js_num(o, "d", 0); }
        }
        js_free(&a2);
        state = FOUND;
      }
    }
  }
  sb_free(&raw); js_free(&a); sb_free(&b);
  return state;
}

static int send_(const char *book, u32 n, const char *mine)
{
  st_buf q, b;
  char day[32];
  u32 status;
  sb_init(&q);
  st_time(day, sizeof day, pl_unix(), 1);
  pl_lock();
  if (g_gen != g_job) { pl_unlock(); sb_free(&q); return WAIT; }
  sb_fmt(&q, "{\"message\":\"Knygele %s\",", day);
  if (g_sha[0]) sb_fmt(&q, "\"sha\":\"%s\",", g_sha);
  st_copy(g_tried, sizeof g_tried, mine); keep();
  pl_unlock();
  sb_str(&q, "\"content\":\""); base64(&q, (const u8 *)book, n); sb_str(&q, "\"}");
  if (q.failed) { sb_free(&q); return FAILED; }
  status = ask("/contents/" FILE_, &q, &b);
  sb_free(&q); sb_free(&b);
  if (status == 409 || status == 422) return -1;       /* there is another one than thought */
  return status == 200 || status == 201 ? OK_ : status == 403 || status == 404 ? NOWRITE : refused(status);
}

static int private_(void)
{
  st_buf b;
  js_arena a;
  js_node *r;
  u32 status = ask("", 0, &b);
  int state = status == 200 ? PUBLIC : refused(status);
  if (status == 200) {
    memset(&a, 0, sizeof a);
    r = js_parse(b.p, b.len, &a);
    if (r && js_bool(r, "private", 0)) state = OK_;
    js_free(&a);
  }
  sb_free(&b);
  return state;
}

static int sync_(void)
{
  char mine[44] = "";
  u32 n = 0;
  int state, round;
  char *book;
  pl_lock(); g_job = g_gen; pl_unlock();
  book = book_bytes(&n);
  if (book) git_sha(mine, book, n);
  if (book_empty()) { pl_free(book); book = 0; }       /* never in the place of one that has something in it */
  if (book && st_eq(mine, g_sha)) { pl_free(book); return OK_; }
  if (!book && g_new) return WAIT;
  state = private_();                                  /* each time: it may have been opened to all since */
  if (state != OK_) { pl_free(book); return state; }
  for (round = 0, state = FAILED; round < 2; round++) {
    if (!g_sha[0] || !book || (g_tried[0] && !st_eq(g_tried, g_sha))) {      /* the last: it was sent, and what came of it is not known */
      int c = compare(mine);
      if (c >= 0) { state = c; break; }
      if (!book) { state = WAIT; if (c == -2 && g_sha[0]) state = OK_; break; }
      if (c == -2 && st_eq(mine, g_sha)) { state = OK_; break; }
    }
    state = send_(book, n, mine);
    if (state != -1) break;
    pl_lock(); if (g_gen == g_job) { g_sha[0] = 0; keep(); } pl_unlock();
    state = FAILED;
  }
  pl_lock();
  if (state == OK_ && book && g_gen == g_job) { st_copy(g_sha, sizeof g_sha, mine); g_at = pl_unix(); keep(); }
  pl_unlock();
  pl_free(book);
  return state;
}

static void worker(void *arg)
{
  u32 seen = 0, at = 0, wait = 0;
  int due = 1;
  (void)arg;
  for (;; pl_sleep(200)) {
    u32 stamp = book_stamp();
    int r;
    if (stamp != seen) { seen = stamp; at = pl_ticks(); due = 1; wait = SETTLE_MS; }
    if (g_again) { g_again = 0; due = 1; wait = 0; }
    if (!due || !g_on || !g_key[0] || g_state == FOUND || pl_ticks() - at < wait || !permit_view()) continue;
    g_busy = 1;
    r = pl_allow_out(1);                               /* the rules are for the whole unit: only for as long as it takes */
    if (r) pl_log("going online for the copy is not allowed: %x", (u32)r);
    r = sync_();
    pl_allow_out(0);
    permit_release();                                  /* after every job, as Homebrew does */
    pl_lock();
    if (g_again || g_gen != g_job || !g_on || !g_key[0]) rest();         /* something was changed meanwhile: what came of it is of no use */
    else { g_state = r; if (r == OK_ || r == WAIT) due = 0; }
    pl_unlock();
    g_busy = 0;
    at = pl_ticks(); wait = wait < RETRY_MS ? RETRY_MS : wait * 2 > RETRY_MAX ? RETRY_MAX : wait * 2;
  }
}

/* ---- the key on a stick ----------------------------------------------------------------------------- */
static int key_char(char c) { return st_isdigit(c) || c == '_' || (st_lower(c) >= 'a' && st_lower(c) <= 'z'); }
static int repo_char(char c) { return key_char(c) || c == '-' || c == '.'; }

static void read_key(const char *path)
{
  char *t = pl_read_all(path, 0, 65536), key[256] = "", repo[150] = "";
  const char *p;
  u32 n, slash = 0;
  if (!t) return;
  if ((p = st_find(t, "github_pat_")) != 0) for (n = 0; key_char(p[n]) && n + 1 < sizeof key; n++) { key[n] = p[n]; key[n + 1] = 0; }
  if ((p = st_find(t, "saugykla")) != 0) {
    for (p += 8; *p == ' ' || *p == '=' || *p == ':' || *p == '\t'; p++) {}
    for (n = 0; (repo_char(p[n]) || p[n] == '/') && n + 1 < sizeof repo; n++) { repo[n] = p[n]; repo[n + 1] = 0; slash += p[n] == '/'; }
    if (slash != 1 || repo[0] == '/' || repo[n - 1] == '/' || st_find(repo, "..")) repo[0] = 0;
  }
  if (!key[0] && (st_find(t, "ghp_") || st_find(t, "gho_"))) g_stick = "wide";
  else if (st_len(key) < 40) g_stick = "empty";
  else if (!repo[0]) g_stick = "norepo";
  else if (g_seen = 1, g_held) g_stick = "held";
  else {
    pl_lock();
    if (!st_eq(key, g_key) || !st_eq(repo, g_repo)) {
      if (!st_eq(repo, g_repo)) g_sha[0] = g_tried[0] = 0;
      st_copy(g_key, sizeof g_key, key); st_copy(g_repo, sizeof g_repo, repo);
      g_on = 1; g_at = 0; g_new = 0;
      keep(); rest(); changed();
      pl_log("a key was read from a USB stick");
    }
    pl_unlock();
    g_stick = "read";
  }
  memset(key, 0, sizeof key);
  pl_free(t);
}

static void on_file(void *ctx, const char *name, int isdir)
{
  char path[340], low[80];
  u32 i, n = st_len(name);
  if (isdir || n < 5 || n >= sizeof low) return;
  for (i = 0; i <= n; i++) low[i] = st_lower(name[i]);
  if (!st_eq(low + n - 4, ".txt") || !st_starts(low, "knygele")) return;
  st_fmt(path, sizeof path, "%s\\%s", (const char *)ctx, name);
  read_key(path);
}

static void on_stick(void *ctx, const char *name, int isdir)
{
  char dir[60];
  (void)ctx;
  if (!isdir || !st_istarts(name, "UH") || st_len(name) > 50) return;
  if (!g_stick[0]) g_stick = "nofile";
  st_fmt(dir, sizeof dir, "\\%s", name);
  pl_list(dir, on_file, dir);
}

/* ---- for the screen --------------------------------------------------------------------------------- */
void cloud_json(st_buf *b, int look)
{
  if (look) { g_stick = ""; g_seen = 0; pl_list("\\", on_stick, 0); if (!g_seen) g_held = 0; }
  pl_lock();
  sb_fmt(b, "{\"state\":\"%s\",\"busy\":%s,\"stick\":\"%s\",\"at\":%u,\"repo\":", STATE[g_state], g_busy ? "true" : "false", look ? g_stick : "", g_at);
  sb_json(b, g_repo);
  sb_fmt(b, ",\"empty\":%s,\"found\":{\"ok\":%s,\"records\":%u,\"km\":%u,\"day\":%u}}", book_empty() ? "true" : "false", g_f_ok ? "true" : "false", g_f_records, g_f_km, g_f_day);
  pl_unlock();
}

const char *cloud_do(const char *what)
{
  const char *e = 0;
  char p[340];
  if (st_eq(what, "on") || st_eq(what, "off")) {
    pl_lock(); g_on = st_eq(what, "on"); if (g_state != FOUND || !g_on) rest(); keep(); changed(); pl_unlock();
  }
  else if (st_eq(what, "now")) g_again = 1;
  else if (st_eq(what, "forget")) {
    pl_lock();
    path_of(p, "cloud.json.tmp"); pl_delete(p); if (pl_exists(p)) e = "The key cannot be removed.";
    path_of(p, "cloud.json"); pl_delete(p); if (pl_exists(p)) e = "The key cannot be removed.";
    if (!e) { memset(g_key, 0, sizeof g_key); g_repo[0] = g_sha[0] = g_tried[0] = 0; g_at = 0; g_held = 1; rest(); changed(); }
    pl_unlock();
    if (e) return e;
    path_of(p, "book.json.cloud"); pl_delete(p);
  }
  else if (st_eq(what, "restore") || st_eq(what, "keep")) {
    if (g_state != FOUND) return "There is nothing to choose.";
    if (what[0] == 'r') e = book_restore(); else g_new = book_empty();
    if (e) return e;
    pl_lock(); st_copy(g_sha, sizeof g_sha, g_found); keep(); rest(); changed(); pl_unlock();
    path_of(p, "book.json.cloud"); pl_delete(p);
  }
  else return "There is no such thing.";
  return 0;
}

void cloud_start(const char *test_server)
{
  char p[340], *t;
  u32 n = 0;
  js_arena a;
  js_node *r;
  g_server = test_server;
  if (test_server) http_allow_plain(1);
  path_of(p, "cloud.json");
  if (!pl_exists(p)) { char q[340]; path_of(q, "cloud.json.tmp"); if (pl_exists(q)) pl_rename(q, p); }      /* the power went while it was being written */
  t = pl_read_all(p, &n, 8192);
  memset(&a, 0, sizeof a);
  r = t ? js_parse(t, n, &a) : 0;
  if (r && js_num(r, "v", 0) == 1) {
    st_copy(g_key, sizeof g_key, js_str(r, "key", "")); st_copy(g_repo, sizeof g_repo, js_str(r, "repo", ""));
    st_copy(g_sha, sizeof g_sha, js_str(r, "sha", "")); st_copy(g_tried, sizeof g_tried, js_str(r, "tried", ""));
    g_on = js_num(r, "on", 1) == 1; g_at = js_num(r, "at", 0);
  }
  js_free(&a); pl_free(t);
  if (book_begun() && (g_sha[0] || g_tried[0])) { g_sha[0] = g_tried[0] = 0; keep(); }      /* what is there may be more than is left here: the owner is asked */
  book_settle();                                       /* only now: after that the book looks like any other */
  rest();
  pl_thread(worker, 0);
}
