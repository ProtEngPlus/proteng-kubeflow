import datetime
import json
import os

from src.const import EVALUATION_SERVICE_NAME, EVALUATION_STAGE_ID

from pkg.common.publisher import publishWithRetry
from pkg.common.report import parseBody


def _publish(message):
    publishWithRetry(
        os.environ["RABBITMQ_URL"],
        "job_status_event",
        json.dumps(message),
    )


def publish_completed(request_body, results):
    message = {
        "service_name": EVALUATION_SERVICE_NAME,
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "data": {
            "job_id": request_body.job_id,
            "stage_id": EVALUATION_STAGE_ID,
            "status": "COMPLETED",
            "evaluation_run_id": request_body.evaluation_run_id,
            "plugin": request_body.plugin,
            "evaluation_results": results,
            "error": "",
        },
    }

    _publish(message)


def publish_failed(request_body, error):
    message = {
        "service_name": EVALUATION_SERVICE_NAME,
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "data": {
            "job_id": request_body.job_id,
            "stage_id": EVALUATION_STAGE_ID,
            "status": "FAILED",
            "evaluation_run_id": request_body.evaluation_run_id,
            "plugin": request_body.plugin,
            "evaluation_results": [],
            "error": str(error),
        },
    }

    _publish(message)


def publish_failed_from_body(body, error, logger):
    data = parseBody(body)
    job_id = str(data.get("job_id") or "")
    if not job_id:
        logger.error(f"cannot report failure, message carries no job id: {error}")
        return False

    message = {
        "service_name": EVALUATION_SERVICE_NAME,
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "data": {
            "job_id": job_id,
            "stage_id": EVALUATION_STAGE_ID,
            "status": "FAILED",
            "evaluation_run_id": str(data.get("evaluation_run_id") or ""),
            "plugin": str(data.get("plugin") or ""),
            "evaluation_results": [],
            "error": error,
        },
    }

    try:
        _publish(message)
    except Exception as err:  # noqa: BLE001 -- nothing left to try, keep consuming
        logger.error(
            f"job id {job_id}: could not report failure {error!r}: "
            f"Unexpected {err=}, {type(err)=}"
        )
        return False
    logger.info(f"job id {job_id}: reported FAILED to conductor: {error}")
    return True
