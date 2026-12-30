/* no_route.c - this app never goes online: no firewall rules, no routes. Only 127.0.0.1 is used. */
#include "util/util.h"
#include "platform/platform.h"
#include "platform/win.h"

int pl_allow_out(int on) { (void)on; return 0; }
void bind_internet(int s, u32 target) { (void)s; (void)target; }
int add_host_route(u32 dest) { (void)dest; return -1; }
