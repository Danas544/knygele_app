/* unit.cpp - what the collapsed tile shows, passed on from the service through the block in core/link.h.
 * Nothing is asked of the car: no position, no signals. */
#include "view.h"
#include "../core/link.h"

static link_block *g_link;
static WeatherShell *g_shell;

static void tile()
{
  static unsigned seen;
  char text[64];
  wchar_t wt[64];
  unsigned s = LINK_LOAD(g_link->tile_seq);
  if (s == seen || (s & 1)) return;
  for (int i = 0; i < 64; i++) text[i] = g_link->tile_text[i];
  if (LINK_LOAD(g_link->tile_seq) != s) return;           /* written meanwhile: the next time */
  text[63] = 0;
  seen = s;
  if (MultiByteToWideChar(65001, 0, text, -1, wt, 64) <= 0) wt[0] = 0;
  shell_tile(g_shell, wt, L"");
}

class UnitPump : public QObject {
public:
  UnitPump() : QObject(0) {}
  const QMetaObject *metaObject() const override { return qobject_meta_import; }   /* no signals or slots of its own */
protected:
  void timerEvent(QTimerEvent *) override { tile(); }
};

void unit_start(WeatherShell *shell)
{
  g_shell = shell;
  HANDLE h = CreateFileMappingW(INVALID_HANDLE_VALUE, 0, PAGE_READWRITE, 0, sizeof(link_block), LINK_MAP);
  g_link = h ? (link_block *)MapViewOfFile(h, FILE_MAP_ALL_ACCESS, 0, 0, sizeof(link_block)) : 0;
  if (!g_link) { ihu_log(L"[book] no shared memory with the service, error %u", GetLastError()); return; }
  UnitPump *p = new (ihu_alloc(sizeof(UnitPump) + 64)) UnitPump();
  ihu_log(L"[book] looking after the tile, timer %d", p->startTimer(1000, Qt::CoarseTimer));
}
