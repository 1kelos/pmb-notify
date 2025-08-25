import sys

from imapwatcher import IMAPWatcher
from settings import load_config
from tray import create_tray

if __name__ == "__main__":
    if sys.platform != "win32":
        print("This program is intended for Windows.")
        sys.exit(1)

    config = load_config()
    watcher = IMAPWatcher(config)
    watcher.start()
    tray_icon = create_tray(watcher)
    tray_icon.run()
