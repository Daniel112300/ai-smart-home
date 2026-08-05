import re


class DeviceProvisioningService:
    def __init__(self, repository, port_validator, esp_claw_client):
        self.repository = repository
        self.port_validator = port_validator
        self.esp_claw_client = esp_claw_client

    def create_draft_device(self, payload):
        required = {"name", "device_type", "capabilities", "port_key", "connection_type"}
        if not required.issubset(payload):
            return None, self._error("VALIDATION_FAILED", "新增 Device 資料不完整。")
        capabilities = payload.get("capabilities") or []
        error = self.port_validator.validate_device_definition(
            payload["device_type"],
            capabilities,
        )
        if error:
            return None, error
        error = self.validate_port_assignment(
            payload["port_key"],
            payload["device_type"],
            capabilities,
        )
        if error:
            return None, error
        device_key = payload.get("device_key") or self._device_key(payload["name"])
        if not device_key or not re.fullmatch(r"[a-z0-9]+(?:_[a-z0-9]+)*", device_key):
            return None, self._error("VALIDATION_FAILED", "無法建立有效 Device Key。")
        provisioning_source = payload.get("provisioning_source", "manual")
        if provisioning_source not in {"built_in", "manual", "esp_claw"}:
            return None, self._error("VALIDATION_FAILED", "Provisioning Source 無效。")
        draft = {
            **payload,
            "device_key": device_key,
            "metadata": payload.get("metadata") or {},
            "provisioning_source": provisioning_source,
        }
        try:
            device = self.repository.create_provisioning_draft(draft)
        except ValueError as exception:
            return None, self._error("PROVISIONING_CONFLICT", str(exception))
        return self._result(device), None

    def validate_port_assignment(self, port_key, device_type, capabilities, device_id=None):
        return self.port_validator.validate_port_assignment(
            port_key,
            device_type,
            capabilities,
            device_id,
        )

    def test_device_connection(self, device_id, options=None):
        options = options or {}
        device = self.repository.get_registry_device(device_id)
        if not device:
            return None, self._error("DEVICE_NOT_FOUND", "找不到指定 Device。")
        if device["provisioning_status"] not in {"draft", "failed"}:
            return None, self._error("DEVICE_NOT_IN_DRAFT", "Device 不在可測試狀態。")
        provisioning_capabilities = [
            capability for capability in device["capabilities"]
            if capability not in {"turn_on", "turn_off", "set_temperature"}
        ]
        requested_port = options.get("port_key")
        if requested_port and requested_port != device["port_key"]:
            error = self.validate_port_assignment(
                requested_port,
                device["device_type"],
                provisioning_capabilities,
                device["device_id"],
            )
            if error:
                return None, error
            device = self.repository.reassign_provisioning_port(
                device_id,
                requested_port,
            )
        error = self.validate_port_assignment(
            device["port_key"],
            device["device_type"],
            provisioning_capabilities,
            device["device_id"],
        )
        if error:
            self.mark_failed(device_id, error["code"], error["message"])
            return None, error

        request = {
            "device_id": device["device_id"],
            "device_key": device["device_key"],
            "device_type": device["device_type"],
            "capabilities": provisioning_capabilities,
            "port_key": device["port_key"],
            **options,
        }
        self.repository.begin_provisioning_test(device_id, request)
        skill_result = self.esp_claw_client.create_skill(request)
        self.repository.add_provisioning_history(
            device_id,
            device["assigned_port_id"],
            "skill_created",
            "success" if skill_result["success"] else "failed",
            request,
            skill_result,
            skill_result.get("error_code"),
            skill_result["message"],
        )
        if not skill_result["success"]:
            self.mark_failed(
                device_id,
                skill_result.get("error_code", "ESP_CLAW_UNAVAILABLE"),
                skill_result["message"],
            )
            return None, self._error(
                skill_result.get("error_code", "ESP_CLAW_UNAVAILABLE"),
                skill_result["message"],
            )

        test_result = self.esp_claw_client.test_skill(skill_result["skill_reference"])
        self.repository.add_provisioning_history(
            device_id,
            device["assigned_port_id"],
            "hardware_tested",
            "success" if test_result["success"] else "failed",
            {"skill_reference": skill_result["skill_reference"]},
            test_result,
            test_result.get("error_code"),
            test_result["message"],
        )
        if not test_result["success"]:
            self.esp_claw_client.remove_skill(skill_result["skill_reference"])
            self.mark_failed(
                device_id,
                test_result.get("error_code", "DEVICE_TEST_FAILED"),
                test_result["message"],
            )
            return None, self._error(
                test_result.get("error_code", "DEVICE_TEST_FAILED"),
                test_result["message"],
            )
        tested = self.repository.complete_provisioning_test(
            device_id,
            skill_result["skill_reference"],
            test_result,
        )
        return self._result(tested), None

    def activate_device(self, device_id):
        device = self.repository.get_registry_device(device_id)
        if not device:
            return None, self._error("DEVICE_NOT_FOUND", "找不到指定 Device。")
        if device["provisioning_status"] != "testing" or not device.get("test_passed"):
            return None, self._error("DEVICE_TEST_FAILED", "Device 尚未通過測試。")
        activated = self.repository.activate_provisioned_device(device_id)
        return self._result(activated), None

    def mark_failed(self, device_id, error_code, message):
        return self.repository.fail_provisioning(device_id, error_code, message)

    def cancel_provisioning(self, device_id):
        device = self.repository.get_registry_device(device_id)
        if not device:
            return None, self._error("DEVICE_NOT_FOUND", "找不到指定 Device。")
        if device["provisioning_status"] == "active":
            return None, self._error("PROVISIONING_CONFLICT", "Active Device 不可取消新增。")
        if device.get("skill_reference"):
            self.esp_claw_client.remove_skill(device["skill_reference"])
        cancelled = self.repository.cancel_provisioning(device_id)
        return self._result(cancelled), None

    def get_progress(self, device_id):
        device = self.repository.get_registry_device(device_id)
        return self._result(device) if device else None

    def get_history(self, device_id):
        return self.repository.list_provisioning_history(device_id)

    def _result(self, device):
        return {
            "device": device,
            "esp_claw": self.esp_claw_client.get_status(),
        }

    @staticmethod
    def _device_key(name):
        key = re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")
        return key or f"device_{__import__('uuid').uuid4().hex[:10]}"

    @staticmethod
    def _error(code, message):
        return {"code": code, "message": message}
