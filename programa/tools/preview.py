#!/usr/bin/env python3
"""See and use the app on a PC: its real screen in a window and the real service behind it.

    python build.py host           once, and after changing the service
    python tools/preview.py        [--half] [--fresh]

  --half      the half screen (748 x 397, the free part of the app's place on the home screen) and not the full one
  --fresh     begin with an empty book
  H in the window changes between the two sizes. A change of a file in qml/ is on the screen at once, R does the same by hand. Needs PySide6 (pip install PySide6-Essentials)."""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(HERE, "build", "preview", "unit")
SVC = os.path.join(HERE, "build", "host", "booksvc.exe")
sys.path.insert(0, HERE)


def main():
    if not os.path.isfile(SVC):
        sys.exit("build the PC service first: python build.py host")
    try:
        from PySide6.QtCore import QFileSystemWatcher, QTimer, QUrl
        from PySide6.QtGui import QGuiApplication, QKeySequence, QShortcut
        from PySide6.QtQuick import QQuickView
    except ImportError:
        sys.exit("the preview needs PySide6: pip install PySide6-Essentials")
    if "--fresh" in sys.argv:
        shutil.rmtree(ROOT, ignore_errors=True)
    os.makedirs(os.path.join(ROOT, "HDD3", "Qt", "0x000000C8", "app"), exist_ok=True)
    shutil.copy2(os.path.join(HERE, "content", "cacert.pem"), os.path.join(ROOT, "HDD3", "Qt", "0x000000C8", "app"))
    svc = os.path.join(os.path.dirname(ROOT), "booksvc.exe")
    try:
        shutil.copy2(SVC, svc)                               # a copy runs, so that the service can be built again while the window is open
    except OSError:
        pass                                                 # another window runs it
    service = subprocess.Popen([svc, "--root", ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))      # no black window beside it
    try:
        app = QGuiApplication(sys.argv[:1])
        view = QQuickView()
        view.setTitle("Knygelė – peržiūra kompiuteryje")
        view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
        qml = os.path.join(HERE, "qml")
        half = ["--half" in sys.argv]

        def size(to):
            half[0] = to
            view.rootObject().setProperty("layoutState", 3 if to else 4)
            view.resize(748, 397 if to else 856)

        def load():
            view.setSource(QUrl())
            view.engine().clearComponentCache()
            view.setSource(QUrl.fromLocalFile(os.path.join(qml, "main.qml")))
            if view.errors():
                print("\n".join(e.toString() for e in view.errors()), flush=True)      # half written, perhaps: the next change loads it again
                return
            size(half[0])
            view.rootObject().fullScreenAsked.connect(lambda: size(False))
            files.addPaths([os.path.join(qml, f) for f in os.listdir(qml)])         # an editor may have put a new file in place of the old
        files = QFileSystemWatcher([qml])
        soon = QTimer(singleShot=True, interval=300)
        soon.timeout.connect(load)
        files.fileChanged.connect(lambda _: soon.start())
        files.directoryChanged.connect(lambda _: soon.start())
        load()
        QShortcut(QKeySequence("H"), view).activated.connect(lambda: size(not half[0]))
        QShortcut(QKeySequence("R"), view).activated.connect(load)
        view.showNormal()
        app.exec()
    finally:
        service.kill()


if __name__ == "__main__":
    main()
