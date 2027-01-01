/* cloud.c - a copy of the book in a private GitHub repository of the owner's own.
 *
 * The owner signs in with a code: it is shown here, entered on a phone at github.com/login/device, and GitHub gives this unit a
 * key for the one repository chosen there (github.h says who asks). Nothing in the package opens anybody's book. The key is
 * kept in the app's folder, and neither logged nor shown. It is good for eight hours, and the one that comes with it for
 * getting the next, once, for six months.
 *
 * Each version of a file has a number there, the SHA-1 that git reckons from its bytes, so it is known without asking
 * whether the book there is the one here. A book there that this app did not put there itself is never written over: the
 * owner says which of the two it is to be - unless nothing was changed here since the two were the same: then the one there,
 * which somebody put right on a computer, is simply the newer one, and is taken. Nothing is sent to a repository that others can read. */
#include "app.h"
#include "platform/platform.h"
#include "net/net.h"
#include "github.h"
#include <bearssl.h>

#define HOST "https://api.github.com"
#define WEB "https://github.com"
#define USUAL "knygele-duomenys"                      /* the repository, if several are open to us */
#define FILE_ "automobilis.json"
#define ANSWER_MAX (3u << 20)
#define SETTLE_MS 3000u                               /* after a change: another may follow */
#define RETRY_MS 30000u
#define RETRY_MAX 600000u

enum { NOKEY, OFF, WAIT, OK_, FOUND, BADKEY, NOREPO, NOWRITE, PUBLIC, FAILED, CLOCK };
static const char *const STATE[] = { "nokey", "off", "wait", "ok", "found", "badkey", "norepo", "nowrite", "public", "failed", "clock" };

/* kept in cloud.json; all of it under pl_lock */
static char g_key[1024], g_repo[150];
static char g_refresh[1024]; static u32 g_until;      /* for the next key, "": this one does not end; when it ends */
static char g_sha[44];                                /* the version there that this book goes on from; "": not known */
static char g_tried[44];                              /* the last one sent, whether an answer came or not */
static u32 g_on = 1, g_at;                            /* g_at: when the two were last the same */

static volatile int g_state = NOKEY, g_busy, g_again;
static u32 g_gen, g_job;                              /* g_gen: a new one with each change of key, repository or choice; g_job: the one the work at hand began with */
static int g_clock;                                   /* the last answer failed for the unit's clock */

/* signing in; under pl_lock too, but for g_device, which only the worker uses */
enum { NONE, ASKING, CODE, CHOOSE };
static volatile int g_sign; static u32 g_turn, g_mine;      /* g_turn: a new one with each beginning and end; g_mine: the one the request at hand is for */
static char g_code[24], g_device[128], g_new_key[1024], g_new_refresh[1024]; static u32 g_new_until;
static u32 g_every, g_next, g_end, g_looked;          /* ms between two questions; ticks: of the next, of the code's end, of the last look at the page */
static const char *g_why = "";                        /* what is in the way */
static char g_found[44];                              /* the version there that the owner is asked about */
static u32 g_f_records, g_f_km, g_f_day; static int g_f_ok;
static int g_new;                                     /* the owner begins an empty book and does not want the one there */
static const char *g_server;
#define PEEK_MS 600000u                               /* how often the one there is looked at while the app is on the screen */
static volatile int g_peek = 1, g_fresh;              /* look at it with the next job; a newer one is in book.json.cloud */
static volatile u32 g_polled; static u32 g_taken_n;   /* the last question of the screen; how many were taken since the start */
static int g_peeked;                                  /* only the worker: it was looked at */

static void path_of(char *p, const char *file) { st_fmt(p, 340, "%s\\%s", g_data, file); }

static void keep(void)
{
  char p[340];
  st_buf b;
  sb_init(&b);
  sb_str(&b, "{\"v\":1,\"repo\":"); sb_json(&b, g_repo); sb_str(&b, ",\"key\":"); sb_json(&b, g_key); sb_str(&b, ",\"refresh\":"); sb_json(&b, g_refresh);
  sb_fmt(&b, ",\"until\":%u,\"on\":%u,\"sha\":\"%s\",\"tried\":\"%s\",\"at\":%u}", g_until, g_on, g_sha, g_tried, g_at);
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
  char url[340], head[1100], err[260] = "";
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

/* a question outside the repository: a form, or a list read with a key; the JSON in *r, which a and b hold */
static u32 talk(const char *url, const st_buf *form, const char *key, int (*stop)(void), st_buf *b, js_arena *a, js_node **r)
{
  char head[1100], err[260] = "";
  st_sink s;
  int rc;
  sb_init(b); memset(a, 0, sizeof *a); memset(&s, 0, sizeof s); *r = 0; g_clock = 0;
  s.data = into; s.ctx = b; s.max = ANSWER_MAX;
  if (form) { s.put = form->p; s.put_len = form->len; s.form = 1; }
  if (key) { st_fmt(head, sizeof head, "Authorization: Bearer %s", key); s.header = head; }
  http_background(stop);
  rc = http_get(url, &s, err, sizeof err);
  memset(head, 0, sizeof head);
  if (rc) { if (s.status < 400) { g_clock = st_find(err, "clock") != 0; s.status = 0; } pl_log("sign-in: %s", err); return s.status; }
  *r = js_parse(b->p, b->len, a);
  return s.status;
}

static u32 seconds(js_node *r, const char *k, u32 usual) { u32 v = js_num(r, k, usual); return v < 1 || v > 400u * 86400u ? usual : v; }

/* the next key for the one that ended; what GitHub gives is kept before it is used: the old one is no good any more */
static int renew(void)
{
  st_buf q, b;
  js_arena a;
  js_node *r;
  char url[300];
  const char *key;
  u32 status;
  int state = FAILED;
  sb_init(&q);
  pl_lock();
  sb_str(&q, "client_id="); sb_str(&q, g_server ? "test" : GITHUB_CLIENT); sb_str(&q, "&grant_type=refresh_token&refresh_token="); sb_str(&q, g_refresh);
  pl_unlock();
  st_fmt(url, sizeof url, "%s/login/oauth/access_token", g_server ? g_server : WEB);
  status = q.failed ? 0 : talk(url, &q, 0, stopped, &b, &a, &r);
  if (q.failed) return FAILED;
  key = r ? js_str(r, "access_token", "") : "";
  pl_lock();
  if (g_gen != g_job) state = WAIT;
  else if (key[0] && st_len(key) < sizeof g_key && st_len(js_str(r, "refresh_token", "")) < sizeof g_refresh) {
    st_copy(g_key, sizeof g_key, key); st_copy(g_refresh, sizeof g_refresh, js_str(r, "refresh_token", ""));
    g_until = pl_unix() + seconds(r, "expires_in", 28800); keep(); state = OK_;
  }
  else if (status == 400 || status == 401 || (r && js_str(r, "error", "")[0])) state = BADKEY;
  else if (g_clock) state = CLOCK;
  pl_unlock();
  pl_log("copy: a new key: %s", STATE[state]);
  memset(q.p, 0, q.len);
  sb_free(&q); js_free(&a); sb_free(&b);
  return state;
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
  int state, round, same;
  char *book;
  pl_lock(); g_job = g_gen; pl_unlock();
  book = book_bytes(&n);
  if (book) git_sha(mine, book, n);
  if (book_empty()) { pl_free(book); book = 0; }       /* never in the place of one that has something in it */
  same = book && st_eq(mine, g_sha);
  g_peeked = 1;
  if (same && !g_peek) { pl_free(book); return OK_; }
  if (!book && g_new) return WAIT;
  state = OK_;
  if (g_refresh[0] && pl_unix() + 300 >= g_until) state = renew();
  if (state == OK_) {
    state = private_();                                /* each time: it may have been opened to all since */
    if (state == BADKEY && g_refresh[0] && (state = renew()) == OK_) state = private_();
  }
  if (same) {                                          /* nothing to send: only whether it was changed there */
    pl_free(book);
    if (state == OK_) state = compare(mine);
    if (state == FAILED || state == CLOCK) { g_peeked = 0; return OK_; }      /* the copy is as good as it was */
    if (state == FOUND && g_f_ok) { pl_lock(); if (g_gen == g_job) g_fresh = 1; pl_unlock(); return OK_; }
    return state == -1 || state == -2 ? OK_ : state;
  }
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

/* ---- signing in ------------------------------------------------------------------------------------- */
static int left(void) { return g_turn != g_mine; }

static void sign_to(int step)                         /* under pl_lock */
{
  g_turn++; g_sign = step; g_code[0] = 0; g_next = pl_ticks(); g_every = 5000;
  memset(g_new_key, 0, sizeof g_new_key); memset(g_new_refresh, 0, sizeof g_new_refresh);
}

/* the repository the owner opened to us: the only one, or the one with the usual name. Its name, or "" and g_why */
static void choose(char *repo, u32 cap)
{
  st_buf b, b2;
  js_arena a, a2;
  js_node *r, *r2, *e, *o;
  char url[340], one[150] = "", usual[150] = "";
  u32 n = 0, all = 0;
  const char *why = "none";
  repo[0] = 0;
  st_fmt(url, sizeof url, "%s/user/installations", g_server ? g_server : HOST);
  if (talk(url, 0, g_new_key, left, &b, &a, &r) != 200 || !r) { js_free(&a); sb_free(&b); g_why = g_clock ? "clock" : "net"; return; }
  e = js_get(r, "installations");
  for (e = e ? e->child : 0; e && n < 5; e = e->next, n++) {
    st_fmt(url, sizeof url, "%s/user/installations/%u/repositories?per_page=100", g_server ? g_server : HOST, js_num(e, "id", 0));
    if (talk(url, 0, g_new_key, left, &b2, &a2, &r2) != 200 || !r2) { js_free(&a2); sb_free(&b2); why = g_clock ? "clock" : "net"; all = 0; break; }
    all += js_num(r2, "total_count", 0);
    o = js_get(r2, "repositories");
    for (o = o ? o->child : 0; o; o = o->next) {
      const char *name = js_str(o, "full_name", "");
      if (st_len(name) >= sizeof one) continue;
      if (!js_bool(o, "private", 0)) { if (all == 1 || st_ieq(js_str(o, "name", ""), USUAL)) why = "public"; continue; }
      st_copy(one, sizeof one, name);
      if (st_ieq(js_str(o, "name", ""), USUAL)) st_copy(usual, sizeof usual, name);
    }
    js_free(&a2); sb_free(&b2);
  }
  js_free(&a); sb_free(&b);
  if (usual[0]) st_copy(repo, cap, usual);
  else if (all == 1 && one[0]) st_copy(repo, cap, one);
  else g_why = all > 1 && !st_eq(why, "public") ? "many" : why;
}

static void sign_step(void)
{
  st_buf q, b;
  js_arena a;
  js_node *r;
  char url[300], repo[150];
  const char *e;
  int step;
  u32 status, n;
  pl_lock(); g_mine = g_turn; step = g_sign; pl_unlock();
  if (step == CHOOSE) {
    if (pl_ticks() - g_end < 0x80000000u) { pl_lock(); if (!left()) { sign_to(NONE); g_why = "expired"; } pl_unlock(); return; }
    choose(repo, sizeof repo);
    pl_lock();
    if (!left() && repo[0]) {
      if (!st_eq(repo, g_repo)) { g_sha[0] = g_tried[0] = 0; g_at = 0; }
      st_copy(g_repo, sizeof g_repo, repo); st_copy(g_key, sizeof g_key, g_new_key); st_copy(g_refresh, sizeof g_refresh, g_new_refresh);
      g_until = g_new_until; g_on = 1; g_new = 0; g_why = "";
      keep(); rest(); changed(); sign_to(NONE);
      pl_log("signed in");
    }
    pl_unlock();
    return;
  }
  if (step == CODE && pl_ticks() - g_end < 0x80000000u) {      /* too late for this code: another one, if somebody is looking */
    pl_lock(); if (!left()) { int seen = pl_ticks() - g_looked < 10000; sign_to(seen ? ASKING : NONE); g_why = seen ? "" : "expired"; } pl_unlock();
    return;
  }
  sb_init(&q);
  sb_str(&q, "client_id="); sb_str(&q, g_server ? "test" : GITHUB_CLIENT);
  if (step == CODE) { sb_str(&q, "&grant_type=urn:ietf:params:oauth:grant-type:device_code&device_code="); sb_str(&q, g_device); }
  st_fmt(url, sizeof url, step == CODE ? "%s/login/oauth/access_token" : "%s/login/device/code", g_server ? g_server : WEB);
  if (q.failed) return;
  status = talk(url, &q, 0, left, &b, &a, &r);
  pl_lock();
  if (left()) {}
  else if (!r && status >= 400 && status < 429) { sign_to(NONE); g_why = "refused"; }
  else if (!r) g_why = g_clock ? "clock" : "net";
  else if (step == ASKING) {
    e = js_str(r, "user_code", "");
    for (n = 0; st_isdigit(e[n]) || e[n] == '-' || (st_lower(e[n]) >= 'a' && st_lower(e[n]) <= 'z'); n++) {}
    if (n && !e[n] && n < sizeof g_code && js_str(r, "device_code", "")[0] && st_len(js_str(r, "device_code", "")) < sizeof g_device) {
      st_copy(g_code, sizeof g_code, e); st_copy(g_device, sizeof g_device, js_str(r, "device_code", ""));
      g_every = seconds(r, "interval", 5) * 1000u; g_end = pl_ticks() + seconds(r, "expires_in", 900) * 1000u; g_sign = CODE; g_why = "";
    } else { sign_to(NONE); g_why = "refused"; }
  } else {
    const char *key = js_str(r, "access_token", ""), *more = js_str(r, "refresh_token", "");
    e = js_str(r, "error", "");
    g_why = "";
    if (key[0] && st_len(key) < sizeof g_new_key && st_len(more) < sizeof g_new_refresh) {
      u32 until = pl_unix() + seconds(r, "expires_in", 28800);
      sign_to(CHOOSE);
      st_copy(g_new_key, sizeof g_new_key, key); st_copy(g_new_refresh, sizeof g_new_refresh, more); g_new_until = until;
      g_end = pl_ticks() + 900000u;
    }
    else if (st_eq(e, "slow_down")) g_every += 5000;
    else if (st_eq(e, "expired_token")) g_end = pl_ticks();
    else if (!st_eq(e, "authorization_pending")) { sign_to(NONE); g_why = st_eq(e, "access_denied") ? "denied" : "refused"; }
  }
  pl_unlock();
  sb_free(&q); js_free(&a); sb_free(&b);
}

static void worker(void *arg)
{
  u32 seen = 0, at = 0, wait = 0, looked = 0, pause = PEEK_MS;
  int due = 1;
  (void)arg;
  for (;; pl_sleep(200)) {
    u32 stamp = book_stamp();
    int r;
    if (stamp != seen) { seen = stamp; at = pl_ticks(); due = 1; wait = SETTLE_MS; }
    if (g_sign && pl_ticks() - g_next < 0x80000000u && permit_view()) {
      if (pl_allow_out(1)) pl_log("going online to sign in is not allowed");
      sign_step();
      pl_allow_out(0); permit_release();
      pl_lock(); if (!left()) g_next = pl_ticks() + g_every; pl_unlock();
    }
    if (g_again) { g_again = 0; due = 1; wait = 0; }
    if (!due && g_state == OK_ && pl_ticks() - looked > pause && pl_ticks() - g_polled < 10000u) { g_peek = 1; due = 1; wait = 0; }
    if (!due || !g_on || !g_key[0] || g_fresh || g_state == FOUND || pl_ticks() - at < wait || !permit_view()) continue;
    g_busy = 1;
    r = pl_allow_out(1);                               /* the rules are for the whole unit: only for as long as it takes */
    if (r) pl_log("going online for the copy is not allowed: %x", (u32)r);
    r = sync_();
    if (g_peek || r != OK_) { looked = pl_ticks(); pause = g_peeked ? PEEK_MS : 60000u; }
    g_peek = 0;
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

/* ---- for the screen --------------------------------------------------------------------------------- */
void cloud_json(st_buf *b, int look)
{
  g_polled = pl_ticks();
  if (look) g_looked = g_polled;
  pl_lock();
  sb_fmt(b, "{\"state\":\"%s\",\"busy\":%s,\"sign\":%u,\"code\":\"%s\",\"why\":\"%s\",\"app\":\"" GITHUB_APP "\",\"taken\":%u,\"at\":%u,\"repo\":", STATE[g_state], g_busy ? "true" : "false", (u32)g_sign, g_code, g_why, g_taken_n, g_at);
  sb_json(b, g_repo);
  sb_fmt(b, ",\"empty\":%s,\"found\":{\"ok\":%s,\"records\":%u,\"km\":%u,\"day\":%u}}", book_empty() ? "true" : "false", g_f_ok ? "true" : "false", g_f_records, g_f_km, g_f_day);
  pl_unlock();
}

void cloud_take(void)
{
  char mine[44] = "", p[340], *book;
  const char *e = "changed here meanwhile";
  u32 n = 0;
  if (!g_fresh) return;
  book = book_bytes(&n);
  if (book) git_sha(mine, book, n);
  pl_free(book);
  if (mine[0] && st_eq(mine, g_sha)) e = book_restore(0);      /* the one that goes is there as well, among the older ones */
  pl_lock();
  if (!e) { st_copy(g_sha, sizeof g_sha, g_found); g_at = pl_unix(); keep(); g_taken_n++; changed(); }
  g_fresh = 0;
  pl_unlock();
  path_of(p, "book.json.cloud"); pl_delete(p);
  pl_log("copy: a newer book from there: %s", e ? e : "taken");
}

const char *cloud_do(const char *what)
{
  const char *e = 0;
  char p[340];
  if (st_eq(what, "on") || st_eq(what, "off")) {
    pl_lock(); g_on = st_eq(what, "on"); if (g_state != FOUND || !g_on) rest(); keep(); changed(); pl_unlock();
  }
  else if (st_eq(what, "now")) g_again = 1;
  else if (st_eq(what, "signin")) {
    if (!g_server && !GITHUB_CLIENT[0]) return "Signing in is not set up.";
    pl_lock(); sign_to(ASKING); g_why = ""; g_looked = pl_ticks(); pl_unlock();
  }
  else if (st_eq(what, "cancel")) { pl_lock(); sign_to(NONE); g_why = ""; pl_unlock(); }
  else if (st_eq(what, "forget")) {
    pl_lock();
    path_of(p, "cloud.json.tmp"); pl_delete(p); if (pl_exists(p)) e = "The key cannot be removed.";
    path_of(p, "cloud.json"); pl_delete(p); if (pl_exists(p)) e = "The key cannot be removed.";
    if (!e) { memset(g_key, 0, sizeof g_key); memset(g_refresh, 0, sizeof g_refresh); g_until = 0; g_repo[0] = g_sha[0] = g_tried[0] = 0; g_at = 0; rest(); changed(); sign_to(NONE); g_why = ""; }
    pl_unlock();
    if (e) return e;
    path_of(p, "book.json.cloud"); pl_delete(p);
  }
  else if (st_eq(what, "restore") || st_eq(what, "keep")) {
    if (g_state != FOUND) return "There is nothing to choose.";
    if (what[0] == 'r') e = book_restore(1); else g_new = book_empty();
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
    st_copy(g_refresh, sizeof g_refresh, js_str(r, "refresh", "")); g_until = js_num(r, "until", 0);
    g_on = js_num(r, "on", 1) == 1; g_at = js_num(r, "at", 0);
  }
  js_free(&a); pl_free(t);
  if (book_begun() && (g_sha[0] || g_tried[0])) { g_sha[0] = g_tried[0] = 0; keep(); }      /* what is there may be more than is left here: the owner is asked */
  book_settle();                                       /* only now: after that the book looks like any other */
  rest();
  pl_thread(worker, 0);
}
