import asyncio
import json
import os
import sys
import threading

sys.path.append("../../")

import aio_pika
import aio_pika.abc
from dotenv import load_dotenv

load_dotenv()

from src.const import MMSEQS2_BUCKET_NAME, MMSEQS2_SERVICE_NAME, MMSEQS2_STAGE_ID
from src.model.model import RequestMMseqs2Body
from src.service.run_mmseqs2 import runMMseqs2Thread

from pkg.common.consume import consumeMessages
from pkg.common.errors import describeError
from pkg.common.jobs import JobTracker
from pkg.common.logger import getLogger
from pkg.common.mq import jobFailureReporter
from pkg.common.shutdown import install_sigterm_handler, run_until_stopped

stop = threading.Event()
tracker = JobTracker()
reportFailure = jobFailureReporter(
    MMSEQS2_SERVICE_NAME, MMSEQS2_BUCKET_NAME, MMSEQS2_STAGE_ID
)


async def handle_message(body, logger):
    logger.info("[x] Messaged Received")
    try:
        requestBody = RequestMMseqs2Body(**json.loads(body))
        logger.info(f"[x] Received message: {requestBody.dict()}")

        mmseqs2Param = requestBody.config
        mmseqs2Param.sequence = requestBody.input
        jobId = requestBody.job_id
        queryResultId = requestBody.query_result_id
        randomState = requestBody.config.random_state
        del mmseqs2Param.random_state
    except Exception as e:  # noqa: BLE001 -- must stay alive on bad messages
        logger.error(f"Error processing message: {e}")
        await asyncio.to_thread(reportFailure, body, describeError(e), logger)
        return

    await tracker.run(
        runMMseqs2Thread, args=(mmseqs2Param, jobId, queryResultId, randomState)
    )


async def main(loop):
    logger = getLogger("Consumer")
    conn_url = os.getenv("RABBITMQ_URL")
    binding_key = "query.mmseqs2"

    try:
        logger.info("Connecting to RabbitMQ")
        connection = await aio_pika.connect_robust(conn_url, loop=loop)
        logger.info("Connected to RabbitMQ")
    except Exception as e:  # noqa: BLE001 -- exit cleanly on connect failure
        logger.fatal(f"Error connecting to RabbitMQ: {e}")
        return

    async with connection:
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=1)

        exchange = await channel.declare_exchange(
            "logs_topic", aio_pika.ExchangeType.TOPIC
        )

        queue = await channel.declare_queue(
            "mmseqs2_queue",
            durable=True,
            arguments={"x-single-active-consumer": True},
        )
        await queue.bind(exchange, routing_key=binding_key)

        logger.info("Consuming messages")

        if await run_until_stopped(
            consumeMessages(queue, logger, handle_message, reportFailure),
            stop,
            can_stop=lambda: tracker.active() == 0,
        ):
            logger.info("SIGTERM received - no longer taking new jobs")


RECONNECT_DELAY_SECONDS = 5
if __name__ == "__main__":
    install_sigterm_handler(stop)
    supervisorLogger = getLogger("Supervisor")
    while not stop.is_set():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(main(loop))
        except Exception as e:  # noqa: BLE001 -- retry forever
            supervisorLogger.error(f"Unexpected error from main(): {e}")
        finally:
            loop.close()
        if stop.is_set():
            break
        if tracker.active():
            supervisorLogger.info(
                f"Waiting for {tracker.active()} running job(s) before reconnecting"
            )
            tracker.wait()
        supervisorLogger.info(
            f"main() exited - reconnecting in {RECONNECT_DELAY_SECONDS}s"
        )
        stop.wait(RECONNECT_DELAY_SECONDS)
    supervisorLogger.info(f"Waiting for {tracker.active()} running job(s) to finish")
    tracker.wait()
    supervisorLogger.info("All jobs finished - exiting")
