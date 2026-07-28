from uuid import uuid4

from app.clients.esp_claw_client import EspClawClient


class MockEspClawClient(EspClawClient):
    """Test double only. It never creates Lua or contacts real hardware."""

    mode = "mock"

    def __init__(self):
        self.skills = {}

    def create_skill(self, provisioning_request):
        if provisioning_request.get("simulate_create_failure"):
            return {
                "success": False,
                "error_code": "ESP_CLAW_UNAVAILABLE",
                "message": "Mock ESP-Claw 模擬建立失敗。",
            }
        skill_reference = f"mock-skill-{uuid4().hex}"
        self.skills[skill_reference] = dict(provisioning_request)
        return {
            "success": True,
            "skill_reference": skill_reference,
            "simulated": True,
            "message": "Mock ESP-Claw 已模擬建立 Skill reference。",
        }

    def test_skill(self, skill_reference):
        request = self.skills.get(skill_reference)
        if not request:
            return {
                "success": False,
                "error_code": "DEVICE_TEST_FAILED",
                "message": "找不到 Mock Skill reference。",
            }
        if request.get("simulate_test_failure"):
            return {
                "success": False,
                "error_code": "DEVICE_TEST_FAILED",
                "message": "Mock ESP-Claw 模擬設備測試失敗。",
            }
        return {
            "success": True,
            "simulated": True,
            "message": "Mock ESP-Claw 模擬設備測試成功。",
        }

    def remove_skill(self, skill_reference):
        self.skills.pop(skill_reference, None)
        return {"success": True, "simulated": True}

    def get_status(self):
        return {
            "mode": "mock",
            "status": "mock",
            "connected": False,
            "message": "目前使用 Mock ESP-Claw，未連接真實 ESP-Claw。",
        }
