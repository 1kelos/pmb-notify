# PMB Notify

A lightweight tray bar app for Windows that monitors your Proton Mail Bridge for new unread messages and notifies you when it finds it.

> [!IMPORTANT]
> PMB Notify does *not* connect to Proton Mail directly. It connects only to your locally installed Proton Mail Bridge.
> Do not configure it with your Proton Mail password, the Bridge uses its own password.

## Requirements

1. [Proton Mail Bridge](https://proton.me/mail/bridge)
2. See `requirements.txt` for required Python libraries

## Installation/usage

```
$ python -m pip install -r requirements.txt
$ python main.py
```

The program will launch silently and live in your tray. Right click the tray icon and open Settings to configure your username, password, host and port. Settings will be saved to `config.json`.

When PMB Notify finds a new unread e-mail it will display a notification. Click the notification to open Proton Mail in your web browser.

## Limitations

* PMB Notify only supports connecting to Proton Mail Bridge using **STARTTLS**
* PMB Notify does not support loading exported certificates from Proton Mail Bridge (it skips certificate checks during connection)