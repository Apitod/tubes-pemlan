"""Pengujian unit sederhana MemoryLogTracker (Materi 1)."""
from backend.audit_log.tracker import LogEntry, MemoryLogTracker

def test_tracker():
    t = MemoryLogTracker()
    t.record_log(LogEntry("10.0.0.1", "/", 200))
    t.record_log(LogEntry("10.0.0.2", "/api/packages", 201))
    t.record_log(LogEntry("10.0.0.1", "/tidak-ada", 404))
    t.record_log(LogEntry("10.0.0.3", "/api/demo-error", 500))
    assert t.total_requests() == 4
    assert t.unique_ips() == 3
    freq = t.get_frequency_by_status()
    assert freq[200] == 1 and freq[404] == 1 and freq[500] == 1
    endpoints = t.get_endpoints_by_status()
    assert "/tidak-ada" in endpoints[404]
    print("test_tracker OK:", t.snapshot())

if __name__ == "__main__":
    test_tracker()
