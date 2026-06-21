from __future__ import annotations

from .base import Sender


class LogOnlySender(Sender):
    def send(self, *args, **kwargs):
        return {"sent": False, "mode": "log-only"}
