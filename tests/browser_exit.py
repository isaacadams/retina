"""Keep disposable Linux profiles intact until the browser has exited."""
from contextlib import contextmanager
import os
from pathlib import Path
import time


def identity(pid):
    # comm can contain spaces and parentheses. The suffix starts at field 3.
    try:
        fields = Path(f"/proc/{pid}/stat").read_text().rsplit(") ", 1)[1].split()
    except ProcessLookupError:
        return None
    except FileNotFoundError:
        return None
    return None if fields[0] in ("Z", "X") else fields[19]  # field 22, start time


@contextmanager
def closing_browser(home):
    lock = Path(home) / "profile-default" / "SingletonLock"
    try:
        # Chromium's Linux profile lock points to hostname-PID.
        pid = int(os.readlink(lock).rsplit("-", 1)[1])
    except FileNotFoundError:
        yield
        return
    started = identity(pid)
    yield
    deadline = time.monotonic() + 5
    while started is not None and identity(pid) == started:
        if time.monotonic() >= deadline:
            raise TimeoutError("Managed Chromium still running 5 seconds after close")
        time.sleep(.025)
