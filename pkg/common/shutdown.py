import asyncio
import contextlib
import signal


def install_sigterm_handler(stop):
    signal.signal(signal.SIGTERM, lambda signum, frame: stop.set())


async def run_until_stopped(consume, stop, poll_seconds=1, can_stop=None):
    consuming = asyncio.create_task(consume)
    stopping = asyncio.create_task(_wait_for(stop, poll_seconds, can_stop))
    done, _ = await asyncio.wait(
        {consuming, stopping}, return_when=asyncio.FIRST_COMPLETED
    )
    if stopping in done:
        consuming.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await consuming
        return True
    stopping.cancel()
    consuming.result()
    return False


async def _wait_for(stop, poll_seconds, can_stop=None):
    while not (stop.is_set() and (can_stop is None or can_stop())):
        await asyncio.sleep(poll_seconds)
