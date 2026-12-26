import asyncio
import concurrent.futures
import os
import threading


class JobTracker:
    def __init__(self, status_path=".active_jobs"):
        self._status_path = status_path
        self._lock = threading.Lock()
        self._idle = threading.Condition(self._lock)
        self._active = 0
        self._write()

    def start(self, target, args=(), done=None):
        with self._lock:
            self._active += 1
            self._write()
        thread = threading.Thread(target=self._run, args=(target, args, done))
        try:
            thread.start()
        except Exception:
            self._finish()
            raise
        return thread

    async def run(self, target, args=()):
        done = concurrent.futures.Future()
        self.start(target, args, done)
        return await asyncio.wrap_future(done)

    def active(self):
        with self._lock:
            return self._active

    def wait(self, timeout=None):
        with self._lock:
            return self._idle.wait_for(lambda: self._active == 0, timeout)

    def _run(self, target, args, done=None):
        try:
            value = target(*args)
        except BaseException as exc:  # noqa: BLE001 -- handed to whoever waits
            self._finish()
            if done is None:
                raise
            done.set_exception(exc)
        else:
            self._finish()
            if done is not None:
                done.set_result(value)

    def _finish(self):
        with self._lock:
            self._active -= 1
            self._write()
            self._idle.notify_all()

    def _write(self):
        tmp = f"{self._status_path}.tmp"
        with open(tmp, "w") as f:
            f.write(f"{self._active}\n")
        os.replace(tmp, self._status_path)
