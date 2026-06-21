from __future__ import annotations

from abc import ABC, abstractmethod


class Sender(ABC):
    @abstractmethod
    def send(self, *args, **kwargs):
        raise NotImplementedError
