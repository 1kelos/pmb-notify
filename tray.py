from pystray import Icon, MenuItem as item, Menu
from PIL import Image
from settings import SettingsWindow

ICON_FILE = "assets/icon.png"

def create_tray(watcher):
    """Create the tray icon and its menu settings"""
    def on_settings():
        SettingsWindow(watcher).open()

    def on_exit(icon):
        watcher.stop()
        icon.stop()

    try:
        icon_image = Image.open(ICON_FILE)
    except (FileNotFoundError, OSError) as e:
        icon_image = Image.new("RGB", (32, 32), color="gray")
        print(f"Error loading icon: {e}")

    menu = Menu(item("Settings", on_settings), item("Exit", on_exit))
    tray = Icon("PMB Notify", icon_image, "PMB Notify", menu=menu)
    return tray
