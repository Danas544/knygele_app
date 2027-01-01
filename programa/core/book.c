/* book.c - the car's book. Nothing here goes online: that is cloud.c.
 *
 * The unit gives its apps no odometer. So the owner's readings are kept, and between them the book goes on by what the
 * car has driven a day on average. Everything is due by kilometres or by date, whichever comes first. */
#include "app.h"
#include "platform/platform.h"

enum { TASK = 1, UNTIL = 2, COST = 4, EVE = 8, TURN = 16 };       /* UNTIL: has a date it is valid to, as an insurance has; EVE: taken for a year, it ends the day before that day comes round; TURN: due when the season turns */
typedef struct { const char *key, *name; u8 what, on; u32 km, months; } kind;
/* Only the oil's interval is the owner's own word and the service's what the car counts down from (by months the sources differ); the inspection is every two years by
 * law, an insurance is for one. All others start without one: the owner takes it from the service book. */
static const kind KINDS[] = {
  { "oil", "Tepalai", TASK, 1, 15000, 12 }, { "service", "Volvo servisas", TASK, 1, 30000, 0 },
  { "ta", "Techninė apžiūra", TASK | UNTIL, 1, 0, 24 }, { "tpvca", "Draudimas", TASK | UNTIL | EVE, 1, 0, 12 }, { "kasko", "Kasko", TASK | UNTIL | EVE, 0, 0, 12 },
  { "erad", "ERAD tepalai", TASK, 0, 0, 0 }, { "gearbox", "Greičių dėžės tepalai", TASK, 0, 0, 0 },
  { "tyres", "Padangų keitimas", TASK | TURN, 1, 0, 0 }, { "brakes", "Stabdžiai", TASK, 0, 0, 0 }, { "fluid", "Stabdžių skystis", TASK, 0, 0, 0 },
  { "cabin", "Salono filtras", TASK, 0, 0, 0 }, { "air", "Oro filtras", TASK, 0, 0, 0 }, { "plugs", "Žvakės", TASK, 0, 0, 0 },
  { "belt", "Diržas", TASK, 0, 0, 0 }, { "battery", "Akumuliatorius", TASK, 0, 0, 0 },
  { "repair", "Remontas", COST, 0, 0, 0 }, { "parts", "Dalys", COST, 0, 0, 0 }, { "wash", "Plovykla", COST, 0, 0, 0 }, { "fuel", "Kuras", COST, 0, 0, 0 },
  { "parking", "Stovėjimas", COST, 0, 0, 0 }, { "tax", "Mokesčiai", COST, 0, 0, 0 }, { "other", "Kita", COST, 0, 0, 0 } };
#define N_KINDS ((int)(sizeof KINDS / sizeof *KINDS))
enum { OIL, SERVICE };
#define OVERDUE_IS_LAW(turn) ((turn) == WINTER)      /* summer tyres may not be driven from 10 November to 31 March; winter ones may be all year */
enum { SUMMER = 1, WINTER };

#define ODO_MAX 400
#define LOG_MAX 4000
#define ML_MAX 300000u
typedef struct { u32 day, km; } reading;
typedef struct { u32 on, km, months, lkm, lday, guess, due; } item;      /* lkm, lday: the last time, as set up by hand; guess: BY_CAR, DAY_TOO: taken from what the car shows, and its day reckoned as well */
enum { BY_CAR = 1, DAY_TOO };
typedef struct { u32 id, day, km, cents, due, ml, saved, typed; u8 k, est, reading, full; } record;      /* typed: the odometer as typed at a fill, which does not fit what is known: kept and shown, and taken as soon as it does; est: the km were only reckoned, and are again whenever a reading comes; reading: it brought one of the odometer */
static reading g_odo[ODO_MAX];
static record g_log[LOG_MAX];
static item g_item[N_KINDS];
static u32 g_nodo, g_nlog, g_next = 1, g_year = 15000, g_stamp = 1;
static u32 g_taken;                                    /* the newest fill that was taken over from Kuras LT */
static u32 g_series;                                   /* and of which list: another one, begun anew there, counts from its own start */
static u32 g_asked;                                    /* the question about the car's own number was answered or left out */
static int g_begun, g_unsaved;                         /* not the book of the last time: begun anew, or an older one; read from elsewhere and not in its place yet */
static int g_trouble;                                  /* COPY, LOST: what became of a book that could not be read, until the owner has seen it */
enum { COPY = 1, LOST };
static struct { reading odo[ODO_MAX]; record log[LOG_MAX]; item items[N_KINDS]; u32 nodo, nlog, next, year, asked, taken, series; } g_was;      /* before a change: back to it when that cannot be written */

/* ---- days (Howard Hinnant's reckoning) ------------------------------------------------------------- */
u32 day_of(int y, int m, int d)
{
  int era; u32 yoe, doy, doe;
  y -= m <= 2; era = y / 400; yoe = (u32)(y - era * 400);
  doy = (u32)((153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1); doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
  return (u32)(era * 146097 + (int)doe - 719468);
}
void day_split(u32 day, int *y, int *m, int *d)
{
  u32 z = day + 719468, era = z / 146097, doe = z - era * 146097, yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365, doy = doe - (365 * yoe + yoe / 4 - yoe / 100), mp = (5 * doy + 2) / 153;
  *d = (int)(doy - (153 * mp + 2) / 5 + 1); *m = (int)(mp < 10 ? mp + 3 : mp - 9); *y = (int)(yoe + era * 400) + (*m <= 2);
}
u32 day_add_months(u32 day, u32 months)
{
  static const u8 LEN[] = { 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31 };
  int y, m, d, most;
  day_split(day, &y, &m, &d);
  m += (int)months - 1; y += m / 12; m = m % 12;
  most = LEN[m] + (m == 1 && ((y % 4 == 0 && y % 100 != 0) || y % 400 == 0));
  return day_of(y, m + 1, d < most ? d : most);
}

/* ---- kept in book.json, and beside it while it is being written ------------------------------------- */
static int find(const char *key) { int i; for (i = 0; i < N_KINDS; i++) if (st_eq(KINDS[i].key, key)) return i; return -1; }

static void defaults(void)
{
  int i;
  for (i = 0; i < N_KINDS; i++) { memset(&g_item[i], 0, sizeof g_item[i]); g_item[i].on = KINDS[i].on; g_item[i].km = KINDS[i].km; g_item[i].months = KINDS[i].months; }
  g_nodo = g_nlog = 0; g_next = 1; g_year = 15000; g_asked = 0; g_taken = g_series = 0;
}

static void name(char *out, const char *end) { st_fmt(out, 340, "%s\\book.json%s", g_data, end); }

/* The new book is written whole as .new, the one there is becomes .bak, and .new takes its place: wherever the power goes, one
 * that can be read is left, and load looks for them in that order. */
static int save(void)
{
  char p[340], t[340], o[340];
  st_buf b;
  u32 i; int k, bad;
  sb_init(&b);
  sb_fmt(&b, "{\"v\":1,\"next\":%u,\"year\":%u,\"asked\":%u,\"taken\":%u,\"series\":%u,\"odo\":[", g_next, g_year, g_asked, g_taken, g_series);
  for (i = 0; i < g_nodo; i++) sb_fmt(&b, "%s{\"d\":%u,\"km\":%u}", i ? "," : "", g_odo[i].day, g_odo[i].km);
  sb_str(&b, "],\n\"items\":[");
  for (k = 0; k < N_KINDS; k++) if (KINDS[k].what & TASK) {
    item *t2 = &g_item[k];
    sb_fmt(&b, "%s{\"k\":\"%s\",\"on\":%u,\"km\":%u,\"mo\":%u,\"lkm\":%u,\"ld\":%u,\"g\":%u,\"due\":%u}", k ? ",\n" : "", KINDS[k].key, t2->on, t2->km, t2->months, t2->lkm, t2->lday, t2->guess, t2->due);
  }
  sb_str(&b, "],\n\"log\":[");
  for (i = 0; i < g_nlog; i++) sb_fmt(&b, "%s{\"id\":%u,\"k\":\"%s\",\"d\":%u,\"km\":%u,\"ct\":%u,\"due\":%u,\"e\":%u,\"r\":%u,\"ml\":%u,\"sv\":%u,\"f\":%u,\"t\":%u}", i ? ",\n" : "", g_log[i].id, KINDS[g_log[i].k].key, g_log[i].day, g_log[i].km, g_log[i].cents, g_log[i].due, (u32)g_log[i].est, (u32)g_log[i].reading, g_log[i].ml, g_log[i].saved, (u32)g_log[i].full, g_log[i].typed);
  sb_str(&b, "]}");
  name(p, ""); name(t, ".new"); name(o, ".bak");
  pl_lock();                                           /* cloud.c reads it meanwhile */
  bad = b.failed || pl_write_all(t, b.p, b.len);
  if (!bad && pl_exists(p)) { pl_delete(o); bad = pl_rename(p, o); }
  if (!bad && pl_rename(t, p)) { bad = 1; pl_rename(o, p); }
  if (bad) pl_delete(t);
  pl_unlock();
  sb_free(&b);
  if (bad) pl_log("the book cannot be written");
  return bad;
}

static u32 upto(u32 v, u32 most) { return v > most ? 0 : v; }

static int load(const char *end)
{
  char p[340], *text;
  u32 n = 0; int k;
  js_arena a;
  js_node *r, *e;
  name(p, end);
  text = pl_read_all(p, &n, 1u << 21);
  if (!text) return 0;
  memset(&a, 0, sizeof a);
  r = js_parse(text, n, &a);
  if (!r || js_num(r, "v", 0) != 1 || !js_get(r, "log")) { js_free(&a); pl_free(text); pl_log("book.json%s cannot be read", end); return 0; }
  defaults();
  g_year = js_num(r, "year", 0); if (g_year < 1000 || g_year > 200000) g_year = 15000;
  g_asked = js_num(r, "asked", 0) == 1;
  g_taken = js_num(r, "taken", 0); g_series = js_num(r, "series", 0);
  e = js_get(r, "odo");
  for (e = e ? e->child : 0; e && g_nodo < ODO_MAX; e = e->next) { g_odo[g_nodo].day = upto(js_num(e, "d", 0), DAY_MAX); g_odo[g_nodo].km = upto(js_num(e, "km", 0), KM_MAX); if (g_odo[g_nodo].day && g_odo[g_nodo].km && (!g_nodo || (g_odo[g_nodo].day > g_odo[g_nodo - 1].day && g_odo[g_nodo].km >= g_odo[g_nodo - 1].km))) g_nodo++; }
  e = js_get(r, "items");
  for (e = e ? e->child : 0; e; e = e->next) if ((k = find(js_str(e, "k", ""))) >= 0) {
    item *t = &g_item[k];
    t->on = js_num(e, "on", 0) == 1; t->km = upto(js_num(e, "km", 0), 500000); t->months = upto(js_num(e, "mo", 0), 240);
    t->lkm = upto(js_num(e, "lkm", 0), KM_MAX); t->lday = upto(js_num(e, "ld", 0), DAY_MAX); t->guess = js_num(e, "g", 0); if (t->guess > DAY_TOO) t->guess = 0; t->due = upto(js_num(e, "due", 0), DAY_MAX);
  }
  for (e = js_get(r, "log")->child; e && g_nlog < LOG_MAX; e = e->next) if ((k = find(js_str(e, "k", ""))) >= 0) {
    record *l = &g_log[g_nlog];
    l->k = (u8)k; l->id = js_num(e, "id", 0); l->day = upto(js_num(e, "d", 0), DAY_MAX); l->km = upto(js_num(e, "km", 0), KM_MAX); l->cents = upto(js_num(e, "ct", 0), CENTS_MAX); l->due = upto(js_num(e, "due", 0), DAY_MAX); l->est = js_num(e, "e", 0) == 1; l->reading = js_num(e, "r", 0) == 1; l->ml = upto(js_num(e, "ml", 0), ML_MAX); l->saved = upto(js_num(e, "sv", 0), CENTS_MAX); l->full = js_num(e, "f", 0) == 1; l->typed = l->est ? upto(js_num(e, "t", 0), KM_MAX) : 0;
    if (l->day) { g_nlog++; if (l->id >= g_next) g_next = l->id + 1; }
  }
  if (js_num(r, "next", 1) > g_next) g_next = js_num(r, "next", 1);
  js_free(&a); pl_free(text);
  return 1;
}

/* a book that cannot be read is never written over: somebody may still get something out of it */
static void aside(void)
{
  char p[340], old[340];
  u32 n;
  name(p, "");
  for (n = 1; n < 100; n++) { st_fmt(old, sizeof old, "%s\\book-old%u.json", g_data, n); if (!pl_exists(old)) { pl_rename(p, old); return; } }
}

void book_start(void)
{
  char p[340];
  int there;
  name(p, ""); there = pl_exists(p);
  defaults();
  if (load("")) { pl_log("the book: %u readings, %u records", g_nodo, g_nlog); return; }
  if (there) aside();
  if (load(".new")) pl_log("the book was read from the one just written");
  else if (load(".bak")) { pl_log("the book was read from the copy of the time before"); g_trouble = COPY; g_begun = 1; }
  else { defaults(); g_begun = 1; pl_log("a new book"); if (there) g_trouble = LOST; return; }
  g_unsaved = 1;
}
void book_settle(void) { if (g_unsaved && !save()) g_unsaved = 0; }

void book_seen(void) { g_trouble = 0; }

static void before(void)
{
  memcpy(g_was.odo, g_odo, sizeof g_odo); memcpy(g_was.log, g_log, sizeof g_log); memcpy(g_was.items, g_item, sizeof g_item);
  g_was.nodo = g_nodo; g_was.nlog = g_nlog; g_was.next = g_next; g_was.year = g_year; g_was.asked = g_asked; g_was.taken = g_taken; g_was.series = g_series;
}

/* what was changed since before() is written, or it did not happen */
static const char *kept(void)
{
  __atomic_add_fetch(&g_stamp, 1, __ATOMIC_RELEASE);
  if (!save()) return 0;
  memcpy(g_odo, g_was.odo, sizeof g_odo); memcpy(g_log, g_was.log, sizeof g_log); memcpy(g_item, g_was.items, sizeof g_item);
  g_nodo = g_was.nodo; g_nlog = g_was.nlog; g_next = g_was.next; g_year = g_was.year; g_asked = g_was.asked; g_taken = g_was.taken; g_series = g_was.series;
  return "The book cannot be written.";
}

u32 book_stamp(void) { return __atomic_load_n(&g_stamp, __ATOMIC_ACQUIRE); }
int book_empty(void) { return !g_nodo && !g_nlog; }
int book_begun(void) { return g_begun; }
char *book_bytes(u32 *n)
{
  char p[340], *t;
  name(p, "");
  pl_lock(); t = pl_read_all(p, n, 1u << 21); pl_unlock();
  return t;
}
const char *book_restore(int aside_)
{
  char p[340], old[340];
  const char *e;
  u32 n;
  before();
  if (aside_ && !book_empty()) {
    name(p, "");
    for (n = 1; n < 100; n++) { st_fmt(old, sizeof old, "%s\\book-old%u.json", g_data, n); if (!pl_exists(old)) break; }
    if (n == 100 || pl_copy(p, old)) return "The book cannot be written.";
  }
  if (!load(".cloud")) return "The copy cannot be read.";
  e = kept();
  if (!e) { g_trouble = 0; pl_log("the book was taken from the copy online: %u readings, %u records", g_nodo, g_nlog); }
  return e;
}

/* ---- the odometer ----------------------------------------------------------------------------------- */
/* Readings and records of days still to come were made while the unit's clock was wrong: they do not count, unless there is nothing else. */
static u32 readings(u32 today) { u32 n = g_nodo; while (n && g_odo[n - 1].day > today) n--; return n ? n : g_nodo; }

static u32 rate(u32 today)                             /* metres a day, of the last 400 days or more */
{
  u32 i = 0, n = readings(today), days, r;
  if (n > 1) {
    const reading *z = &g_odo[n - 1];
    while (i + 1 < n && z->day - g_odo[i + 1].day >= 400) i++;
    days = z->day - g_odo[i].day;
    if (days >= 14 && z->km > g_odo[i].km) { r = (u32)((double)(z->km - g_odo[i].km) * 1000.0 / days); if (r > 0) return r; }
  }
  return g_year * 1000u / 365u;
}
/* the odometer on a day: as read, between two readings, or gone on from the last by what is driven a day */
static u32 km_at(u32 day, u32 today)
{
  u32 n = readings(today), i;
  double v;
  if (!n) return 0;
  if (day >= g_odo[n - 1].day) v = g_odo[n - 1].km + (double)rate(today) * (day - g_odo[n - 1].day) / 1000.0;
  else if (day <= g_odo[0].day) v = g_odo[0].km - (double)rate(today) * (g_odo[0].day - day) / 1000.0;
  else {
    for (i = 1; g_odo[i].day < day; i++) {}
    v = g_odo[i - 1].km + (double)(g_odo[i].km - g_odo[i - 1].km) * (day - g_odo[i - 1].day) / (g_odo[i].day - g_odo[i - 1].day);
  }
  return v < 1.0 ? 1 : v > KM_MAX ? KM_MAX : (u32)v;
}
static u32 now_km(u32 today) { return km_at(g_nodo && g_odo[readings(today) - 1].day > today ? g_odo[readings(today) - 1].day : today, today); }
static int read_on(u32 day) { u32 i; for (i = 0; i < g_nodo; i++) if (g_odo[i].day == day) return 1; return 0; }
void book_at_json(st_buf *b, u32 day, u32 today) { sb_fmt(b, "{\"km\":%u}", km_at(day, today)); }

/* 0: it fits between the others and is kept */
static int read_in(u32 day, u32 km)
{
  u32 i, j, now = pl_unix() / 86400 + 1;
  if (day <= now) while (g_nodo && g_odo[g_nodo - 1].day > now && g_odo[g_nodo - 1].km < km) g_nodo--;      /* read while the clock was ahead: it must not stand in the way until that day comes */
  i = g_nodo;
  while (i && g_odo[i - 1].day > day) i--;
  if (i && g_odo[i - 1].day == day) {                  /* the same day again: the newer word, as long as it fits */
    if ((i > 1 && g_odo[i - 2].km > km) || (i < g_nodo && g_odo[i].km < km)) return 1;
    g_odo[i - 1].km = km; return 0;
  }
  if ((i && g_odo[i - 1].km > km) || (i < g_nodo && g_odo[i].km < km)) return 1;
  if (g_nodo == ODO_MAX) { for (j = 1; j < g_nodo; j++) g_odo[j - 1] = g_odo[j]; g_nodo--; if (i) i--; }
  for (j = g_nodo; j > i; j--) g_odo[j] = g_odo[j - 1];
  g_odo[i].day = day; g_odo[i].km = km; g_nodo++;
  return 0;
}

/* The odometer as typed at a fill. It is taken when it is near what the car must have by then: 1 500 km, and 300 more for each day since
 * the nearest reading, but never more than 8 000, as one wrong figure is 10 000. Else the record keeps it beside the reckoned one. */
static void fit(record *l)
{
  u32 i, now = pl_unix() / 86400 + 1, gap = 400, off, at, before_ = 0, same = 0;
  if (!l->typed || !l->est || l->day > now || !g_nodo) return;
  for (i = 0; i < g_nodo; i++) {
    off = g_odo[i].day > l->day ? g_odo[i].day - l->day : l->day - g_odo[i].day;
    if (off < gap) gap = off;
    if (g_odo[i].day < l->day) before_ = g_odo[i].km; else if (g_odo[i].day == l->day) same = g_odo[i].km;
  }
  at = km_at(l->day, now);
  off = at > l->typed ? at - l->typed : l->typed - at;
  if (off > 8000 || off > 1500 + 300 * gap) return;
  if (same >= l->typed) { if (l->typed < before_) return; }                    /* read later that day: that one stays */
  else if (read_in(l->day, l->typed)) return;
  else l->reading = !same;
  l->km = l->typed; l->typed = 0; l->est = 0;
}
static void fit_all(void) { u32 i; for (i = 0; i < g_nlog; i++) fit(&g_log[i]); }

const char *book_km(u32 km, u32 day, int force)
{
  u32 i, n = 0;
  if (!km || km > KM_MAX || !day || day > DAY_MAX) return "That is not a reading.";
  before();
  if (force) { for (i = 0; i < g_nodo; i++) if (g_odo[i].day < day && g_odo[i].km <= km) g_odo[n++] = g_odo[i]; g_nodo = n; }
  if (read_in(day, km)) return "The odometer was higher before.";
  fit_all();
  return kept();
}

/* ---- what is due ------------------------------------------------------------------------------------ */
typedef struct { int set, about, by_km, by_day, left_km, left_days, days, state, turn; u32 lkm, lday, due, next_km, used; } outlook;
enum { OVER, SOON, FINE, UNSET, OFF };

static record *last_of(int k, u32 today)               /* the latest time it was done, of the records */
{
  record *z = 0; u32 i;
  for (i = 0; i < g_nlog; i++) if (g_log[i].k == k && (g_log[i].day <= today || !today) && (!z || g_log[i].day > z->day || (g_log[i].day == z->day && g_log[i].id > z->id))) z = &g_log[i];
  return z || !today ? z : last_of(k, 0);
}

/* The tyres: summer ones from 1 April, winter ones by 10 November. A change made from March on was the one to summer tyres, from
 * September on the one to winter tyres. What was missed for a whole season is not asked for any more: the next one is. */
static void turn_of(outlook *o, u32 today)
{
  int y, m, d, k, from;
  day_split(today, &y, &m, &d);
  if (!o->lday) { o->lday = today >= day_of(y, 11, 10) ? day_of(y, 11, 10) : today >= day_of(y, 4, 1) ? day_of(y, 4, 1) : day_of(y - 1, 11, 10); o->about = 2; }      /* nothing known: then the right ones are on */
  day_split(o->lday, &from, &m, &d);
  for (k = 0; from + k / 2 <= y + 2; k++) {
    u32 opens = k % 2 ? day_of(from + k / 2, 9, 1) : day_of(from + k / 2, 3, 1);
    if (opens <= o->lday || (o->turn && opens > today)) continue;
    o->turn = k % 2 ? WINTER : SUMMER; o->due = k % 2 ? day_of(from + k / 2, 11, 10) : day_of(from + k / 2, 4, 1);
  }
}

static outlook look(int k, u32 today)
{
  const item *t = &g_item[k];
  const record *z = last_of(k, today);
  u32 km = now_km(today), r = rate(today), u;
  outlook o;
  memset(&o, 0, sizeof o);
  o.lkm = t->lkm; o.lday = t->lday; o.due = t->due;
  if (z && z->day >= t->lday) { o.about = z->est; o.lkm = z->est ? km_at(z->day, today) : z->km; o.lday = z->day; o.due = z->due; }
  if (KINDS[k].what & TURN) { o.due = 0; turn_of(&o, today); }
  else if (t->km && o.lkm && km) { o.by_km = 1; o.next_km = o.lkm + t->km; o.left_km = (int)o.next_km - (int)km; o.days = (int)((double)o.left_km * 1000.0 / r); u = km > o.lkm ? (u32)((double)(km - o.lkm) * 1000.0 / t->km) : 0; o.used = u; }
  if (!o.due && t->months && o.lday && !(KINDS[k].what & TURN)) o.due = day_add_months(o.lday, t->months) - (KINDS[k].what & EVE ? 1 : 0);
  if (o.due) {
    o.by_day = 1; o.left_days = (int)o.due - (int)today;
    if (!o.by_km || o.left_days < o.days) o.days = o.left_days;
    if (o.lday && o.due > o.lday) { u = today > o.lday ? (today - o.lday) * 1000u / (o.due - o.lday) : 0; if (u > o.used) o.used = u; }
    else if (!o.by_km) o.used = o.left_days < 0 ? 1000 : o.left_days > 365 ? 0 : (u32)(365 - o.left_days) * 1000u / 365u;
  }
  if (o.used > 1000) o.used = 1000;
  o.set = o.by_km || o.by_day;
  o.state = !t->on ? OFF : !o.set ? UNSET : (o.by_km && o.left_km <= 0) || (o.by_day && o.left_days < 0) ? OVER : (o.by_km && o.left_km <= 1000) || (o.by_day && o.left_days <= 30) ? SOON : FINE;
  if (o.turn && o.state == OVER && !OVERDUE_IS_LAW(o.turn)) o.state = SOON;
  return o;
}

static void thousands(char *out, u32 cap, u32 v)
{
  if (v >= 1000000) st_fmt(out, cap, "%u\xC2\xA0%c%c%c\xC2\xA0%c%c%c", v / 1000000, '0' + v / 100000 % 10, '0' + v / 10000 % 10, '0' + v / 1000 % 10, '0' + v / 100 % 10, '0' + v / 10 % 10, '0' + v % 10);
  else if (v >= 1000) st_fmt(out, cap, "%u\xC2\xA0%c%c%c", v / 1000, '0' + v / 100 % 10, '0' + v / 10 % 10, '0' + v % 10);
  else st_fmt(out, cap, "%u", v);
}

static void tile(int k, const outlook *o)              /* the most urgent, for the collapsed tile: in words that stay true while nobody looks */
{
  char t[64], n[24];
  u32 s; int same, y, m, d;
  t[0] = 0;
  if (k >= 0 && o->state == OVER) st_fmt(t, sizeof t, "%s: laikas!", KINDS[k].name);
  else if (k >= 0 && o->by_km && (!o->by_day || o->days < o->left_days)) { thousands(n, sizeof n, o->next_km); st_fmt(t, sizeof t, "%s ties %s km", KINDS[k].name, n); }
  else if (k >= 0) { day_split(o->due, &y, &m, &d); st_fmt(t, sizeof t, "%s %s %d-%c%c-%c%c", o->turn == SUMMER ? "Vasarinės padangos" : o->turn ? "Žieminės padangos" : KINDS[k].name, o->turn == SUMMER ? "nuo" : "iki", y, '0' + m / 10, '0' + m % 10, '0' + d / 10, '0' + d % 10); }
  for (s = 0, same = 1; s < sizeof t && same; s++) { same = t[s] == g_link->tile_text[s]; if (!t[s]) break; }
  if (same) return;
  s = LINK_LOAD(g_link->tile_seq) | 1;
  LINK_STORE(g_link->tile_seq, s);
  st_copy(g_link->tile_text, sizeof g_link->tile_text, t);
  LINK_STORE(g_link->tile_seq, s + 1);
}

/* share.json: what is due and what was really burnt, for Skydelis (0x00000072), which shows it behind the wheel and only reads it */
static u32 stretch(const record *to, u32 *ml);
static int goes_before(const record *a, const record *b);
static void share(const outlook *o, u32 today)
{
  static u32 stamp, day;
  char p[340];
  st_buf b;
  const record *at = 0;
  u32 i; int n = 0;
  if (stamp == g_stamp && day == today) return;
  sb_init(&b);
  sb_fmt(&b, "{\"v\":1,\"day\":%u,\"rate\":%u,\"oil\":%d,\"oilKm\":%d,\"oilDue\":%u,\"oilUsed\":%u,\"ta\":%u,\"ins\":%u", today, rate(today), o[OIL].state <= FINE && o[OIL].by_km, o[OIL].left_km, o[OIL].state <= FINE && o[OIL].by_day ? o[OIL].due : 0, o[OIL].used,
         o[find("ta")].state <= FINE ? o[find("ta")].due : 0, o[find("tpvca")].state <= FINE ? o[find("tpvca")].due : 0);
  while (n < 8) {                                      /* the newest first */
    const record *next = 0; u32 ml, far;
    for (i = 0; i < g_nlog; i++) if (g_log[i].ml && (!at || goes_before(&g_log[i], at)) && (!next || goes_before(next, &g_log[i]))) next = &g_log[i];
    if (!next) break;
    at = next; far = stretch(at, &ml);
    if (far) sb_fmt(&b, ",\"use%d\":%u", n++, (ml + far / 2) / far);
  }
  sb_str(&b, "}\n");
  st_fmt(p, sizeof p, "%s\\share.json", g_data);
  if (!b.failed && !pl_write_all(p, b.p, b.len)) { stamp = g_stamp; day = today; }
  sb_free(&b);
}

void book_state_json(st_buf *b, u32 today)
{
  static const char *const STATE[] = { "over", "soon", "fine", "unset", "off" };
  outlook o[N_KINDS];
  int order[N_KINDS], n = 0, i, j, y, m, d;
  u32 t, total = 0;
  if (!today || today > DAY_MAX) today = pl_unix() / 86400;
  for (i = 0; i < N_KINDS; i++) if (KINDS[i].what & TASK) {
    o[i] = look(i, today);
    for (j = n++; j; j--) {
      const outlook *a = &o[order[j - 1]];
      if (a->state < o[i].state || (a->state == o[i].state && (a->state >= UNSET || a->days <= o[i].days))) break;
      order[j] = order[j - 1];
    }
    order[j] = i;
  }
  day_split(today, &y, &m, &d);
  t = day_of(y, 1, 1);
  for (i = 0; i < (int)g_nlog; i++) if (g_log[i].day >= t && g_log[i].day <= day_of(y, 12, 31)) total += g_log[i].cents;
  i = (int)readings(today);
  sb_fmt(b, "{\"version\":\"" ST_VERSION "\",\"stamp\":%u,\"today\":%u,\"trouble\":\"%s\",\"asked\":%s,\"km\":{\"now\":%u,\"last\":%u,\"day\":%u,\"rate\":%u,\"year\":%u,\"known\":%s},\"year\":%d,\"spent\":%u,\"records\":%u,\"items\":[",
         g_stamp, today, g_trouble == COPY ? "copy" : g_trouble == LOST ? "lost" : "", g_asked ? "true" : "false", now_km(today), i ? g_odo[i - 1].km : 0, i ? g_odo[i - 1].day : 0, rate(today), g_year, i ? "true" : "false", y, total, g_nlog);
  for (j = 0; j < n; j++) {
    const outlook *a = &o[order[j]]; const item *s = &g_item[order[j]];
    i = order[j];
    sb_fmt(b, "%s{\"k\":\"%s\",\"until\":%s,\"state\":\"%s\",\"on\":%s,\"km\":%u,\"mo\":%u,\"lkm\":%u,\"lday\":%u,\"about\":%s,\"guess\":%s,\"due\":%u,\"next\":%u,\"byKm\":%s,\"leftKm\":%d,\"byDay\":%s,\"left\":%d,\"days\":%d,\"used\":%u,\"turn\":%d}", j ? "," : "",
           KINDS[i].key, KINDS[i].what & UNTIL ? "true" : "false", STATE[a->state], s->on ? "true" : "false", s->km, s->months, a->lkm, a->lday, a->about ? "true" : "false", a->about == 2 || (s->guess == DAY_TOO && a->lday == s->lday && a->lkm == s->lkm) ? "true" : "false", a->due, a->next_km,
           a->by_km ? "true" : "false", a->left_km, a->by_day ? "true" : "false", a->left_days, a->days, a->used, a->turn);
  }
  sb_str(b, "]}");
  share(o, today);
  tile(n && o[order[0]].state <= FINE ? order[0] : -1, &o[order[0]]);
}

/* What it really burns: from one full tank to the next, both with the odometer read, all that went in since the first. A fill
 * without litres in between says nothing was known of it, and the count begins anew. 0: this record ends no such stretch. */
static int goes_before(const record *a, const record *b) { return a->day != b->day ? a->day < b->day : a->id < b->id; }
static u32 stretch(const record *to, u32 *ml)
{
  const record *at = to;
  u32 i;
  *ml = 0;
  if (KINDS[to->k].what != COST || !st_eq(KINDS[to->k].key, "fuel") || !to->ml || !to->full || to->est || !to->km) return 0;
  for (;;) {
    const record *p = 0;
    *ml += at->ml;
    for (i = 0; i < g_nlog; i++) if (g_log[i].k == to->k && goes_before(&g_log[i], at) && (!p || goes_before(p, &g_log[i]))) p = &g_log[i];
    if (!p || !p->ml) return 0;
    if (p->full && !p->est && p->km) return to->km > p->km ? to->km - p->km : 0;
    at = p;
  }
}

void book_records_json(st_buf *b, u32 year, u32 today)
{
  u32 used = 0, over = 0, saved = 0;
  u32 i, j, total = 0, months[12], sums[N_KINDS], counts[N_KINDS], from, to, first = 0, last = 0;
  int y, m, d, n = 0, k;
  memset(months, 0, sizeof months); memset(sums, 0, sizeof sums); memset(counts, 0, sizeof counts);
  for (i = 0; i < g_nlog; i++) { day_split(g_log[i].day, &y, &m, &d); if (!first || (u32)y < first) first = (u32)y; if ((u32)y > last) last = (u32)y; }
  if (!year) year = last;
  from = year >= 1970 && year < 2134 ? day_of((int)year, 1, 1) : 0; to = from ? day_of((int)year, 12, 31) : 0;
  sb_fmt(b, "{\"year\":%u,\"first\":%u,\"last\":%u,\"items\":[", year, first, last);
  for (j = to; from && j >= from; ) {                  /* the newest first: from day to day backwards, as they are not sorted */
    u32 next = 0;
    for (i = 0; i < g_nlog; i++) if (g_log[i].day <= j && g_log[i].day >= from && g_log[i].day > next) next = g_log[i].day;
    if (!next) break;
    for (i = g_nlog; i-- > 0; ) if (g_log[i].day == next) {
      const record *l = &g_log[i];
      u32 ml, far = stretch(l, &ml);
      if (far) { used += ml; over += far; }
      saved += l->saved;
      day_split(l->day, &y, &m, &d); months[m - 1] += l->cents; sums[l->k] += l->cents; counts[l->k]++; total += l->cents;
      sb_fmt(b, "%s{\"id\":%u,\"k\":\"%s\",\"day\":%u,\"km\":%u,\"about\":%s,\"ct\":%u,\"ml\":%u,\"typed\":%u,\"use\":%u}", n++ ? "," : "", l->id, KINDS[l->k].key, l->day, l->est && l->km ? km_at(l->day, today) : l->km, l->est ? "true" : "false", l->cents, l->ml, l->typed, far ? (ml + far / 2) / far : 0);
    }
    j = next - 1;
  }
  sb_fmt(b, "],\"total\":%u,\"use\":%u,\"over\":%u,\"saved\":%u,\"months\":[", total, over ? (used + over / 2) / over : 0, over, saved);
  for (i = 0; i < 12; i++) sb_fmt(b, "%s%u", i ? "," : "", months[i]);
  sb_str(b, "],\"kinds\":[");
  for (n = 0; ; ) {                                    /* the dearest first */
    int best = -1;
    for (k = 0; k < N_KINDS; k++) if (counts[k] && (best < 0 || sums[k] > sums[best])) best = k;
    if (best < 0) break;
    sb_fmt(b, "%s{\"k\":\"%s\",\"ct\":%u,\"n\":%u}", n++ ? "," : "", KINDS[best].key, sums[best], counts[best]); counts[best] = 0;
  }
  sb_str(b, "]}");
}

/* ---- what the owner tells it ------------------------------------------------------------------------ */
static record *put(int k, u32 day, u32 km, u32 cents, u32 due, int est)
{
  record *l = &g_log[g_nlog++];
  memset(l, 0, sizeof *l);
  l->k = (u8)k; l->id = g_next++; l->day = day; l->km = km; l->cents = cents; l->due = due; l->est = est != 0;
  return l;
}

const char *book_done(const char *key, u32 day, u32 km, u32 cents, u32 due, int with, int sure)
{
  int i, k = find(key), est = km && !sure && !read_on(day), new_ = km && sure && !read_on(day);
  record *l;
  if (k < 0) return "There is no such thing.";
  if (!day || day > DAY_MAX || km > KM_MAX || cents > CENTS_MAX || due > DAY_MAX) return "That is not a date or a number.";
  if ((KINDS[k].what & COST) && !cents) return "A cost needs a price.";
  if (due && (due <= day || !(KINDS[k].what & UNTIL))) return "It cannot end before it starts.";
  if (g_nlog + 4 > LOG_MAX) return "The book is full.";
  before();
  if (km && sure && read_in(day, km)) return "The odometer does not fit between the others.";
  if (km && !sure && !est) km = km_at(day, day);       /* it was read that day */
  l = put(k, day, km, cents, due, est);
  l->reading = new_ != 0;
  if (k == OIL || k == SERVICE) for (i = 0; i < 3; i++) if (with & 1 << i) {      /* done on the same occasion */
    int o = find(i == 0 ? "oil" : i == 1 ? "cabin" : "air");
    if (o != k) { put(o, day, km, 0, 0, est); g_item[o].on = 1; }
  }
  if (KINDS[k].what & TASK) g_item[k].on = 1;
  return kept();
}

const char *book_item(const char *key, const char *what, u32 v)
{
  int k = find(key);
  item *t;
  record *z;
  if (st_eq(key, "car")) {
    before();
    if (st_eq(what, "year") && v >= 1000 && v <= 200000) g_year = v;
    else if (st_eq(what, "asked") && v == 1) g_asked = 1;
    else return "That is not a number for it.";
    return kept();
  }
  if (k < 0 || !(KINDS[k].what & TASK)) return "There is no such thing.";
  before();
  t = &g_item[k];
  z = last_of(k, 0);                                   /* what counts as the last time is what is changed: the record, or what was set up */
  if (z && z->day < t->lday) z = 0;
  if (st_eq(what, "on") && v <= 1) t->on = v;
  else if (st_eq(what, "km") && v <= 500000) t->km = v;
  else if (st_eq(what, "mo") && v <= 240) t->months = v;
  else if (st_eq(what, "lkm") && v <= KM_MAX) {
    if (g_nodo && v > now_km(pl_unix() / 86400 + 1)) return "That is more than the car has driven.";
    if (z) { z->km = v; z->est = 0; } else { t->lkm = v; t->guess = 0; }
  }
  else if (st_eq(what, "lday") && v && v <= DAY_MAX) {
    if (z) { z->day = v; z->due = 0; if (v < t->lday) t->lday = t->lkm = t->guess = t->due = 0; }      /* the corrected record is the owner's last word, not what was set up before it */
    else { t->lday = v; t->guess = 0; t->due = 0; }
  }
  else if (st_eq(what, "due") && v <= DAY_MAX && (KINDS[k].what & UNTIL)) {
    if (v && v <= (z ? z->day : t->lday)) return "It cannot end before it starts.";
    if (z) z->due = v; else t->due = v;
  }
  else return "That is not a number for it.";
  return kept();
}

/* "Service in 18 400 km": of the car's own 30 000, whatever the owner wants for the service, 11 600 are gone since the last. The oil was
 * changed at that service, so it is the same day and reading for both, unless it is known to have been changed after it. When the service
 * was the owner says, or it is reckoned from what the car drives a day. Only with a reading of today: each kilometre that the odometer
 * is wrong would be one for the oil. */
const char *book_volvo(u32 left, u32 today, u32 day)
{
  const u32 whole = KINDS[SERVICE].km;
  u32 km, gone, ago;
  int i;
  const record *z;
  outlook o;
  if (!today || today > DAY_MAX || day > today) return "That is not a date or a number.";
  if (!read_on(today)) return "The odometer first.";
  if (left > whole) return "That is more than the car's own interval.";
  km = km_at(today, today); gone = whole - left;
  if (gone >= km) return "That is more than the car has driven.";
  ago = day ? today - day : (u32)((double)gone * 1000.0 / rate(today));
  if (ago >= today) return "That is more than the car has driven.";
  z = last_of(SERVICE, today);
  if (z && (z->day >= today - ago || (!z->est && z->km > km - gone))) return "There is a newer record of a service.";
  before();
  o = look(OIL, today);
  for (i = OIL; i <= SERVICE; i++) {
    item *t = &g_item[i];
    t->on = 1;
    if (i == OIL && o.lday && !(t->guess && o.lday == t->lday && o.lkm == t->lkm) && (o.lday > today - ago || (!o.about && o.lkm > km - gone))) continue;
    t->lkm = km - gone; t->lday = today - ago; t->due = 0; t->guess = day ? BY_CAR : DAY_TOO;
  }
  return kept();
}

/* The fills that Kuras LT wrote down in its own folder: each is taken once, also when its record is removed here later. Nothing
 * is taken before the book has its first reading, as it may yet be replaced by the copy online. */
void book_fills(void)
{
  char p[340], *text;
  static u32 seen_len, seen_sum;
  u32 i, cut = 0, n = 0, sum = 5381, taken = 0, last = g_taken, series; int k = find("fuel");
  js_arena a;
  js_node *r, *e;
  if (!g_nodo) return;
  for (i = 0; g_data[i]; i++) if (g_data[i] == '\\') { cut = n; n = i; }
  st_copy(p, cut + 1 < sizeof p ? cut + 1 : sizeof p, g_data);
  st_cat(p, sizeof p, "\\" FUEL_ID "\\data\\fills.json");
  if (!pl_exists(p)) return;
  n = 0;
  if (!(text = pl_read_all(p, &n, 262144))) return;
  for (i = 0; i < n; i++) sum = sum * 33 + (u8)text[i];
  sum += g_taken;                                      /* another book, from the copy: look again */
  if (n == seen_len && sum == seen_sum) { pl_free(text); return; }
  memset(&a, 0, sizeof a);
  r = js_parse(text, n, &a);
  e = r ? js_get(r, "fills") : 0;
  if (e) {
    before();
    series = js_num(r, "series", 0);
    if (series != g_series) { g_series = series; g_taken = 0; }
    for (e = e->child; e; e = e->next) {
      u32 id = js_num(e, "id", 0), day = js_num(e, "d", 0), ml = js_num(e, "ml", 0), ct = js_num(e, "ct", 0), km = js_num(e, "km", 0);
      record *l;
      if (id <= g_taken) continue;
      if (g_nlog + 2 > LOG_MAX) break;
      g_taken = id;
      if (!day || day > DAY_MAX || !ml || ml > ML_MAX || !ct || ct > CENTS_MAX) continue;
      l = put(k, day, km_at(day, day), ct, 0, 1);
      l->typed = upto(km, KM_MAX); fit(l);
      l->ml = ml; l->full = js_num(e, "f", 0) == 1; l->saved = upto(js_num(e, "sv", 0), CENTS_MAX);
      taken++;
    }
    if ((g_taken != last || g_series != g_was.series) && kept()) pl_log("the fills could not be taken over");      /* again with the next one, or at the next start */
    else if (taken) pl_log("%u fills taken over from Kuras LT", taken);
  } else pl_log("the fills of Kuras LT cannot be read");
  seen_len = n; seen_sum = sum - last + g_taken;
  js_free(&a); pl_free(text);
}

const char *book_remove(u32 id)
{
  u32 i, j, n = 0;
  before();
  for (i = 0; i < g_nlog; i++) {
    const record *l = &g_was.log[i];
    if (l->id != id) { g_log[n++] = *l; continue; }
    if (l->reading && g_nodo > 1) for (j = 0; j < g_nodo; j++) if (g_odo[j].day == l->day && g_odo[j].km == l->km) {      /* a slip in it was one of the odometer too */
      for (g_nodo--; j < g_nodo; j++) g_odo[j] = g_odo[j + 1];
      break;
    }
  }
  if (n == g_nlog) return "There is no such record.";
  g_nlog = n;
  fit_all();                                           /* what did not fit beside a slip may do so now */
  return kept();
}
