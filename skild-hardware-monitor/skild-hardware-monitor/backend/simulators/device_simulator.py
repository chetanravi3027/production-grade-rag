
import random
from datetime import datetime, timezone


class DeviceSimulator:

    def __init__(self, devices):
        self.devices = {}

        for device in devices:
            self.devices[device["id"]] = {
                **device,
                "status": "online",
                "temperature": round(random.uniform(40, 55), 2),
                "cpu_usage": round(random.uniform(10, 35), 2),
                "failure_mode": None,
                "last_updated": None
            }

    def get_telemetry(self):

        telemetry = []

        for device in self.devices.values():

            if device["failure_mode"] == "offline":
                device["status"] = "offline"

            elif device["failure_mode"] == "overheating":
                device["temperature"] = round(
                    random.uniform(78, 90), 2
                )
                device["status"] = "warning"

            else:
                device["temperature"] = round(
                    max(35, min(70, device["temperature"] +
                    random.uniform(-1, 1))), 2
                )

                device["cpu_usage"] = round(
                    random.uniform(15, 65), 2
                )

                device["status"] = "online"

            device["last_updated"] = datetime.now(
                timezone.utc
            ).isoformat()

            telemetry.append({
                "id": device["id"],
                "name": device["name"],
                "type": device["type"],
                "ip": device["ip"],
                "status": device["status"],
                "temperature": device["temperature"],
                "cpu_usage": device["cpu_usage"],
                "last_updated": device["last_updated"]
            })

        return telemetry

    def set_failure(self, device_id, failure_mode):

        if device_id not in self.devices:
            return False

        if failure_mode not in [None, "offline", "overheating"]:
            return False

        self.devices[device_id]["failure_mode"] = failure_mode

        return True
