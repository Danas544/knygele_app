/* app.h - the car's book: the odometer, what is due when, what it has cost, and the address for the screen */
#pragma once
#include "util/util.h"
#include "link.h"

#define APP_ID "0x000000C8"
#define FUEL_ID "0x000000C7"                          /* Kuras LT, whose fills are taken over */
#define API_PORT 47200

extern char g_app[300], g_data[300];                  /* the app's folder and the one for its data, without a \ at the end */
extern link_block *g_link;

/* ---- book.c. A day is a number of days since 1 January 1970, as the screen's own calendar has it; money is in cents. ---- */
#define DAY_MAX 60000u                                /* the year 2134 */
#define KM_MAX 2000000u
#define CENTS_MAX 10000000u
void book_start(void);
void book_state_json(st_buf *b, u32 today);
void book_records_json(st_buf *b, u32 year, u32 today);      /* 0: the newest year there is */
void book_at_json(st_buf *b, u32 day, u32 today);     /* the odometer on a day, as far as it can be reckoned */
void book_seen(void);                                 /* the owner knows what became of a broken book */
/* 0: done, else why not; the words the screen knows are in qml/Words.js */
const char *book_km(u32 km, u32 day, int force);      /* force: later or higher readings were wrong, and go */
const char *book_done(const char *kind, u32 day, u32 km, u32 cents, u32 due, int with, int sure);      /* km, cents, due 0: not said; with: what was changed on the same occasion, 1 the oil, 2 the cabin filter, 4 the air filter; sure 0: the km are only reckoned */
const char *book_item(const char *kind, const char *key, u32 value);
const char *book_volvo(u32 left, u32 today, u32 day);      /* what the car shows until its service; day: when the last one was, 0: not known */
const char *book_remove(u32 id);
void book_fills(void);                                /* takes over what was filled up in Kuras LT */
u32 book_stamp(void);                                 /* another number after each change */
int book_empty(void);                                 /* nothing was ever written down */
int book_begun(void);                                 /* it is not the book of the last time: a new one, or an older copy */
void book_settle(void);                               /* writes what was read from elsewhere into its place */
char *book_bytes(u32 *n);                             /* book.json as it is; pl_free it */
const char *book_restore(int aside);                  /* book.json.cloud takes the place of the book there is; aside: that one is kept as book-old<n>.json */

/* ---- cloud.c: the copy of the book in the owner's own private GitHub repository ---- */
void cloud_start(const char *test_server);
void cloud_json(st_buf *b, int look);                 /* look: the page is open, so look for a key on a USB stick too */
void cloud_take(void);                                /* a book changed there, while nothing was changed here, takes the place of this one */
const char *cloud_do(const char *what);               /* on, off, now, restore, keep, forget */

u32 day_of(int y, int m, int d);
void day_split(u32 day, int *y, int *m, int *d);
u32 day_add_months(u32 day, u32 months);

int api_serve(u16 port);
int api_take_over(u16 port);                          /* 1: the service of another version ran, and ends */
