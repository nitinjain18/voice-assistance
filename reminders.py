import json
import os
import threading
import time
from datetime import datetime
from typing import List, Dict

class ReminderManager:
    def __init__(self, storage_path: str, speak):
        self.storage_path = storage_path
        self.speak = speak
        self._lock = threading.Lock()
        self._load()

    def _load(self):
        if os.path.exists(self.storage_path):
            try:
                with open(self.storage_path, "r", encoding="utf-8") as f:
                    self.reminders: List[Dict] = json.load(f)
            except Exception:
                self.reminders = []
        else:
            self.reminders = []

    def _save(self):
        with self._lock:
            os.makedirs(os.path.dirname(self.storage_path), exist_ok=True)
            with open(self.storage_path, "w", encoding="utf-8") as f:
                json.dump(self.reminders, f, indent=2)

    def add_reminder(self, when_dt, message: str):
        r = {"when": when_dt.isoformat(), "message": message}
        self.reminders.append(r)
        self._save()

    def pop_due(self):
        now = datetime.now()
        due = []
        remaining = []
        for r in self.reminders:
            try:
                when = datetime.fromisoformat(r["when"])
            except Exception:
                continue
            if when <= now:
                due.append(r)
            else:
                remaining.append(r)
        if due:
            self.reminders = remaining
            self._save()
        return due

    def run_loop(self):
        while True:
            try:
                due = self.pop_due()
                for r in due:
                    self.speak(f"Reminder: {r['message']}")
            except Exception:
                pass
            time.sleep(5)
