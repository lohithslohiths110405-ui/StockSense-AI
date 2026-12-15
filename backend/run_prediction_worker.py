"""Start the standalone prediction outcome worker."""

import logging
import signal
from datetime import datetime
from zoneinfo import ZoneInfo

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.database.connection import verify_database_connection
from app.workers.prediction_worker import run_prediction_outcome_worker


LOGGER = logging.getLogger("stocksense.prediction_worker")


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    verify_database_connection()

    scheduler = BlockingScheduler(timezone=ZoneInfo("UTC"))
    scheduler.add_job(
        run_prediction_outcome_worker,
        trigger=IntervalTrigger(minutes=30),
        id="prediction-outcome-worker",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
        misfire_grace_time=15 * 60,
        next_run_time=datetime.now(tz=ZoneInfo("UTC")),
    )

    def stop_scheduler(signum, frame) -> None:
        LOGGER.info("Stopping prediction worker (signal %s).", signum)
        scheduler.shutdown(wait=False)

    signal.signal(signal.SIGINT, stop_scheduler)
    signal.signal(signal.SIGTERM, stop_scheduler)

    LOGGER.info("Starting prediction outcome worker; interval=30 minutes.")
    scheduler.start()


if __name__ == "__main__":
    main()
