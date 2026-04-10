import time

from main import analyze_log


def analyze_log_event(log_line):
    return analyze_log(log_line)


def monitor_loop(iterable_logs, interval_seconds=1.0):
    for log_line in iterable_logs:
        yield analyze_log_event(log_line)
        time.sleep(interval_seconds)
