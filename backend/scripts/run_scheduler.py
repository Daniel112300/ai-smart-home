from time import sleep

from app import create_app


app = create_app({"DEBUG": False, "START_BACKGROUND_SCHEDULERS": False})
services = app.extensions["services"]
services.automation_scheduler.start()
services.autonomous_scheduler.start()

try:
    while True:
        sleep(60)
finally:
    services.autonomous_scheduler.shutdown()
    services.automation_scheduler.shutdown()
