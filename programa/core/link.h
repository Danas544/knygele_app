/* link.h - what the service tells the view, in a block of shared memory: the words on the collapsed tile, which only
 * the view can hand to the unit. The counter is odd while they are being written. */
#pragma once

#define LINK_MAP L"KnygeleLink"
#define LINK_LOAD(p) __atomic_load_n(&(p), __ATOMIC_ACQUIRE)
#define LINK_STORE(p, v) __atomic_store_n(&(p), (v), __ATOMIC_RELEASE)

typedef struct {
  unsigned tile_seq;                        /* service: grows with each new text */
  char tile_text[64];                       /* service: UTF-8; "" for only the app's name */
} link_block;
