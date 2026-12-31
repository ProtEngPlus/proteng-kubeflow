import json


def parseBody(body):
    try:
        parsed = json.loads(body)
    except Exception:  # noqa: BLE001 -- a body that is not JSON tells us nothing
        return {}
    if not isinstance(parsed, dict):
        return {}
    return parsed


def jobIdFromBody(body):
    return str(parseBody(body).get("job_id") or "")


def failureReporter(publishFailed):
    def report(body, error, logger):
        job_id = jobIdFromBody(body)
        if not job_id:
            logger.error(f"cannot report failure, message carries no job id: {error}")
            return False
        try:
            publishFailed(job_id, error)
        except Exception as err:  # noqa: BLE001 -- nothing left to try, keep consuming
            logger.error(
                f"job id {job_id}: could not report failure {error!r}: "
                f"Unexpected {err=}, {type(err)=}"
            )
            return False
        logger.info(f"job id {job_id}: reported FAILED to conductor: {error}")
        return True

    return report
