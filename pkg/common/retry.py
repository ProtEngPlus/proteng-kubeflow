import logging
import os
import random
import time

logger = logging.getLogger("retry")

# how long to keep retrying before giving up, in seconds
DEFAULT_RETRY_SECONDS = 120
FIRST_DELAY_SECONDS = 2
MAX_DELAY_SECONDS = 32


def retrySeconds():
    raw = os.environ.get("PUBLISH_RETRY_SECONDS", "").strip()
    if not raw:
        return DEFAULT_RETRY_SECONDS
    try:
        return max(0, int(raw))
    except ValueError:
        logger.warning(f"ignoring PUBLISH_RETRY_SECONDS={raw!r}: not a whole number")
        return DEFAULT_RETRY_SECONDS


def nextDelay(delay):
    return delay / 2 + random.uniform(0, delay / 2)


def callWithRetry(action, what, budget=None):
    if budget is None:
        budget = retrySeconds()

    waited = 0
    delay = FIRST_DELAY_SECONDS
    attempt = 0
    while True:
        attempt += 1
        try:
            result = action()
        except Exception as err:  # noqa: BLE001 -- retried, then handed to the caller
            if waited >= budget:
                logger.error(
                    f"giving up on {what} after {attempt} attempt(s) in {waited:.0f}s: "
                    f"Unexpected {err=}, {type(err)=}"
                )
                raise
            sleep = min(nextDelay(delay), budget - waited)
            logger.warning(
                f"attempt {attempt} of {what} failed, retrying in {sleep:.0f}s: "
                f"Unexpected {err=}, {type(err)=}"
            )
            time.sleep(sleep)
            waited += sleep
            delay = min(delay * 2, MAX_DELAY_SECONDS)
        else:
            if attempt > 1:
                logger.info(f"{what} succeeded on attempt {attempt}")
            return result
