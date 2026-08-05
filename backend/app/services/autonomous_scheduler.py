from apscheduler.schedulers.background import BackgroundScheduler


class AutonomousScheduler:
    def __init__(self, service, timezone):
        self.service = service
        self.scheduler = BackgroundScheduler(timezone=timezone, daemon=True)
        self.started = False

    def start(self):
        if self.started:
            return False
        self.scheduler.add_job(
            self.service.evaluate, "interval",
            seconds=self.service.check_interval,
            id="autonomous_evaluation", replace_existing=True,
            max_instances=1, coalesce=True,
        )
        self.scheduler.start()
        self.started = True
        return True

    def shutdown(self):
        if self.started:
            self.scheduler.shutdown(wait=False)
            self.started = False
