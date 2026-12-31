import asyncio

from pkg.common.errors import describeError


async def consumeMessages(queue, logger, handle, report):
    async for message in queue:
        body = message.body.decode()
        try:
            async with message.process(requeue=True, reject_on_redelivered=True):
                await handle(body, logger)
        except Exception as err:  # noqa: BLE001 -- must stay alive after a failed job
            logger.error(f"Error processing message: {err}")
            if not message.redelivered:
                continue

            # rejected without requeue, so this is the last chance to tell conductor
            try:
                await asyncio.to_thread(report, body, describeError(err), logger)
            except Exception as reportErr:  # noqa: BLE001 -- keep consuming either way
                logger.error(
                    f"Error reporting dropped message: Unexpected {reportErr=}, "
                    f"{type(reportErr)=}"
                )
