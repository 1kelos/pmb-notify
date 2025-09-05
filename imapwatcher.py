import time
import ssl
import threading

from email import message_from_bytes
from email.header import decode_header
from imapclient import IMAPClient
from imapclient.exceptions import ProtocolError
from windows_toasts import WindowsToaster, Toast, ToastDisplayImage

MAX_IDLE_SECONDS = 540 # IMAPClient recommendation from docs
CHECK_INTERVAL = 10
MAX_UID_AGE_SECONDS = 3 * 24 * 60 * 60  # 3 days

class IMAPWatcher:
    """Main class for the IMAP watcher"""
    def __init__(self, config):
        """Initiate objects and variables"""
        self.config = config
        self.ssl_ctx = ssl.create_default_context()
        self.ssl_ctx.check_hostname = False # Proton Mail Bridge compatibility
        self.ssl_ctx.verify_mode = ssl.CERT_NONE  # Proton Mail Bridge compatibility
        self.client = None
        self._in_idle = False
        self.notified_uids = {}
        self.monitoring = False
        self.thread = None
        self.stop_flag = False
        self.toaster = WindowsToaster("New e-mail")

    def decode(self, val):
        """Used to decode the fields received from IMAP into utf-8"""
        try:
            parts = decode_header(val)
            return ''.join(
                part.decode(enc or 'utf-8') if isinstance(part, bytes) else part
                for part, enc in parts
            )
        except Exception:
            return str(val or "")

    def notify(self, title, msg):
        """Display a clickable Windows toast notification"""
        toast = Toast()
        toast.text_fields = [title, msg, "Click to open Proton Mail in your browser"]
        toast.launch_action = "https://mail.proton.me/u/0/inbox"
        toast.AddImage(ToastDisplayImage.fromPath("assets/icon.png"))
        self.toaster.show_toast(toast)

    def connect(self):
        """Connect to Proton Mail Bridge"""
        try:
            self.client = IMAPClient(
                self.config["host"],
                port=self.config["port"],
                ssl=False,
                timeout=3,
            )
            self.client.starttls(ssl_context=self.ssl_ctx)
            self.client.login(self.config["username"], self.config["password"])
            self.client.select_folder("INBOX", readonly=True)
            self.client.noop()
            print("Connected")
            return True
        except Exception as e:
            print(f"Connection failed: {e}")
            self.client = None
            return False

    def disconnect(self):
        """Disconnect from Proton Mail Bridge"""
        self.exit_idle()
        try:
            if self.client:
                self.client.logout()
        except Exception:
            pass
        self.client = None

    def exit_idle(self):
        """Stop the IMAP IDLE process
        
        The IMAPClient documentation recommends renewing the IDLE command
        every 10 minutes to not cause weird behaviour.
        """
        if self._in_idle:
            try:
                self.client.idle_done()
            except Exception:
                pass
            self._in_idle = False

    def safe_search(self, criteria):
        """Search inbox for e-mails matching criteria"""
        try:
            return self.client.search(criteria)
        except Exception:
            try:
                self.client.select_folder("INBOX", readonly=True)
                self.client.noop()
                return self.client.search(criteria)
            except Exception as e:
                print(f"Search failed: {e}")
                return []

    def safe_fetch(self, uid):
        """Fetch e-mail"""
        try:
            return self.client.fetch([uid], ["RFC822"])[uid]
        except Exception:
            try:
                self.client.select_folder("INBOX", readonly=True)
                return self.client.fetch([uid], ["RFC822"])[uid]
            except Exception as e:
                print(f"Fetch failed for UID {uid}: {e}")
                return None

    def check_unseen(self):
        """Check for unread e-mails"""
        if not self.client:
            return

        now = time.time()
        self.notified_uids = {
            uid: ts for uid, ts in self.notified_uids.items()
            if now - ts <= MAX_UID_AGE_SECONDS
        }

        uids = self.safe_search(["UNSEEN"])
        new_uids = [uid for uid in uids if uid not in self.notified_uids]
        self.notified_uids.update({uid: now for uid in new_uids})

        if not new_uids:
            return

        if len(new_uids) == 1:
            data = self.safe_fetch(new_uids[0])
            if data:
                email = message_from_bytes(data[b"RFC822"])
                subject = self.decode(email.get("Subject", "No Subject"))
                sender = self.decode(email.get("From", "Unknown"))
                self.notify(f"From: {sender}", subject)
        else:
            self.notify("Unread messages found", f"You have {len(new_uids)} new messages")

        self.notified_uids = {
            uid: ts for uid, ts in self.notified_uids.items() if uid in uids
        }

    def monitor(self):
        max_retries = 12  # Retry for up to 2 minutes
        for attempt in range(max_retries):
            if self.connect():
                break
            print(f"Retrying IMAP connection ({attempt + 1}/{max_retries})...")
            time.sleep(10)
        else:
            print("Failed to connect after max retries.")
            return
        try:
            self.check_unseen()
            while not self.stop_flag:
                self.client.idle()
                self._in_idle = True
                idle_start = time.monotonic()
                try:
                    while not self.stop_flag and (time.monotonic() - idle_start) < MAX_IDLE_SECONDS:
                        self.client.idle_check(timeout=CHECK_INTERVAL)
                        self.check_unseen()
                except (ProtocolError, OSError):
                    break
                finally:
                    self.exit_idle()
        finally:
            self.disconnect()

    def start(self):
        """Start thread"""
        if self.monitoring:
            return
        self.monitoring = True
        self.stop_flag = False
        self.thread = threading.Thread(target=self.monitor, daemon=True)
        self.thread.start()

    def stop(self):
        """Stop thread"""
        self.stop_flag = True
        self.exit_idle()
        if self.thread:
            self.thread.join(timeout=5)
        self.disconnect()
        self.monitoring = False
