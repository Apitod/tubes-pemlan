"""Materi 1 — immutable LogEntry + MemoryLogTracker."""
from abc import ABC, abstractmethod
from collections import Counter, defaultdict
from collections import namedtuple
from typing import Dict, List

LogEntry = namedtuple("LogEntry", ["ip_address", "endpoint", "status_code"])


class ILogTracker(ABC):
    @abstractmethod
    def record_log(self, entry: LogEntry) -> None:
        raise NotImplementedError

    @abstractmethod
    def get_frequency_by_status(self) -> Dict[int, int]:
        raise NotImplementedError


class MemoryLogTracker(ILogTracker):
    def __init__(self) -> None:
        self._frequency: Counter = Counter({200: 0, 404: 0, 500: 0})
        self._endpoints_by_status: defaultdict = defaultdict(list)
        self._unique_ips: set = set()
        self._total = 0

    def record_log(self, entry: LogEntry) -> None:
        if not isinstance(entry, LogEntry):
            raise TypeError("entry harus berupa LogEntry")
        self._total += 1
        self._frequency[entry.status_code] += 1
        self._endpoints_by_status[entry.status_code].append(entry.endpoint)
        self._unique_ips.add(entry.ip_address)

    def get_frequency_by_status(self) -> Dict[int, int]:
        return dict(self._frequency)

    def get_endpoints_by_status(self) -> Dict[int, List[str]]:
        return {code: list(endpoints) for code, endpoints in self._endpoints_by_status.items()}

    def unique_ips(self) -> int:
        return len(self._unique_ips)

    def total_requests(self) -> int:
        return self._total

    def snapshot(self) -> dict:
        return {
            "total_requests": self.total_requests(),
            "frequency_by_status": self.get_frequency_by_status(),
            "endpoints_by_status": self.get_endpoints_by_status(),
            "unique_ips": self.unique_ips(),
        }
// audit log feature
