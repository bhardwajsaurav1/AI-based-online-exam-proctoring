"""
Forensic Audit & Telemetry Logger.
Author: Sole Contributor / Creator
Writes real-time activity events to activity.txt and structured JSON logs.
"""

import json
import threading
import tempfile
import os
from datetime import datetime
import config

class ForensicLogger:
    def __init__(self, txt_path=config.ACTIVITY_LOG_TXT, json_path=config.ACTIVITY_LOG_JSON):
        self.txt_path = txt_path
        self.json_path = json_path
        self.temp_txt = os.path.join(tempfile.gettempdir(), "activity.txt")
        self.temp_json = os.path.join(tempfile.gettempdir(), "activity.json")
        self.lock = threading.Lock()
        self.events = []

    def log_record(self, raw_vector, telemetry_dict=None):
        """
        Appends a frame's log vector to activity.txt and logs/activity.json in a thread-safe manner.
        """
        with self.lock:
            # 1. Write to activity.txt (Standard reference format with /tmp fallback)
            for path in [self.txt_path, self.temp_txt]:
                try:
                    with open(path, "a", encoding="utf-8") as f:
                        f.write(str(raw_vector) + "\n")
                    break
                except Exception:
                    continue

            # 2. Write to activity.json (Structured time-series with /tmp fallback)
            if telemetry_dict:
                self.events.append(telemetry_dict)
                for path in [self.json_path, self.temp_json]:
                    try:
                        with open(path, "w", encoding="utf-8") as f:
                            json.dump(self.events[-500:], f, indent=2)
                        break
                    except Exception:
                        continue

    def get_recent_violations(self, limit=50):
        """Retrieves recently recorded violation events."""
        with self.lock:
            return [e for e in self.events if e.get("is_violation")][-limit:]
