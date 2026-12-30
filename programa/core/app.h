/* app.h - the car's book: the odometer, what is due when, what it has cost, and the address for the screen */
#pragma once
#include "util/util.h"
#include "link.h"

#define APP_ID "0x000000C8"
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
const char *book_done(const char *kind, u32 day, u32 km, u32 cents, u32 due, int oil, int sure);      /* km, cents, due 0: not said; oil 1: the oil was changed with it; sure 0: the km are only reckoned */
const char *book_item(const char *kind, const char *key, u32 value);
const char *book_volvo(u32 left, u32 today, u32 day);      /* what the car shows until its service; day: when the last one was, 0: not known */
const char *book_remove(u32 id);
u32 day_of(int y, int m, int d);
void day_split(u32 day, int *y, int *m, int *d);
u32 day_add_months(u32 day, u32 months);

int api_serve(u16 port);
int api_take_over(u16 port);                          /* 1: the service of another version ran, and ends */
