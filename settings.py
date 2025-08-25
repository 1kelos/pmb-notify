import json
import os
import threading

from tkinter import ttk, messagebox
import tkinter as tk

CONFIG_FILE = "config.json"
DEFAULT_CONFIG = {
    "host": "127.0.0.1",
    "port": 1143,
    "username": "",
    "password": ""
}

def load_config():
    """Load settings from config.json if it exists, otherwise set default values"""
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return {**DEFAULT_CONFIG, **json.load(f)}
    return DEFAULT_CONFIG.copy()

def save_config(config):
    """Save settings to config.json"""
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)

class SettingsWindow:
    """Main class for the Settings window"""
    def __init__(self, watcher):
        self.watcher = watcher

    def open(self):
        """Open the settings window"""
        def build_ui():
            root = tk.Tk()
            root.title("Settings")
            frame = ttk.Frame(root, padding=20)
            frame.pack(fill="both", expand=True)
            entries = {}

            for idx, key in enumerate(["host", "port", "username", "password"]):
                ttk.Label(frame, text=key.title()).grid(row=idx, column=0, sticky="w", pady=2)
                entry = ttk.Entry(frame, width=30, show="*" if key == "password" else "")
                entry.insert(0, str(self.watcher.config.get(key, "")))
                entry.grid(row=idx, column=1, pady=2, sticky="ew")
                entries[key] = entry

            def save():
                """Read values from fields and call save_config to save"""
                try:
                    new_config = {
                        "host": entries["host"].get(),
                        "port": int(entries["port"].get()),
                        "username": entries["username"].get(),
                        "password": entries["password"].get()
                    }
                    save_config(new_config)
                    self.watcher.stop()
                    self.watcher.config = new_config
                    self.watcher.start()
                    messagebox.showinfo("Saved", "Settings have been saved.")
                    root.destroy()
                except (ValueError, OSError) as e:
                    messagebox.showerror("Error", str(e))

            save_button = ttk.Button(frame, text="Save", command=save)
            save_button.grid(row=5, columnspan=2, pady=10)

            root.protocol("WM_DELETE_WINDOW", root.destroy)
            root.mainloop()

        threading.Thread(target=build_ui, daemon=True).start()
