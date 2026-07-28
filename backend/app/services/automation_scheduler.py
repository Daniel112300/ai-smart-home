from threading import Lock

from apscheduler.schedulers.background import BackgroundScheduler


class AutomationScheduler:
    _instance_lock = Lock()
    _started = False

    def __init__(self, engine, timezone):
        self.engine = engine
        self.scheduler = BackgroundScheduler(timezone=timezone, daemon=True)

    def start(self):
        with self._instance_lock:
            if self.__class__._started or not self.engine.enabled:
                return False
            self.scheduler.add_job(
                self.engine.process_sensor_update,
                "interval",
                seconds=self.engine.evaluation_interval,
                id="automation_sensor_evaluation",
                replace_existing=True,
                max_instances=1,
                coalesce=True,
            )
            self.scheduler.add_job(
                self.engine.process_scheduled_rules,
                "interval",
                seconds=self.engine.schedule_interval,
                id="automation_schedule_evaluation",
                replace_existing=True,
                max_instances=1,
                coalesce=True,
            )
            self.scheduler.start()
            self.__class__._started = True
            self.engine.repository.update_automation_engine_status({
                "scheduler_status": "running",
            })
            return True

    def shutdown(self):
        with self._instance_lock:
            if not self.__class__._started:
                return
            self.scheduler.shutdown(wait=False)
            self.__class__._started = False
            self.engine.repository.update_automation_engine_status({
                "scheduler_status": "stopped",
            })
