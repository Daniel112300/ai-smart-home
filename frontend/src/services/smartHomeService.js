import apiClient from "../api/client";


export const smartHomeService = {
    dashboard: () => apiClient.get("/dashboard"),
    environmentLatest: () => apiClient.get("/environment/latest"),
    pollSensors: () => apiClient.post("/sensors/poll", {}),
    sensorLatest: (sensorKey) => apiClient.get(`/sensors/${sensorKey}/latest`),
    sensorHistory: (sensorKey, params = {}) => apiClient.get(
        `/sensors/${sensorKey}/history`,
        { params },
    ),
    sensorHealth: () => apiClient.get("/sensor-health"),
    sensorControllerStatus: (controllerId) => apiClient.get(
        `/controllers/${controllerId}/status`,
    ),
    devices: () => apiClient.get("/devices"),
    deviceRegistry: (params = {}) => apiClient.get("/device-registry", { params }),
    ports: (params = {}) => apiClient.get("/ports", { params }),
    createDeviceDraft: (payload) => apiClient.post("/device-provisioning/drafts", payload),
    testProvisionedDevice: (deviceId, options = {}) => apiClient.post(
        `/device-provisioning/${deviceId}/test`,
        options,
    ),
    activateProvisionedDevice: (deviceId) => apiClient.post(
        `/device-provisioning/${deviceId}/activate`,
        {},
    ),
    cancelProvisioning: (deviceId) => apiClient.post(
        `/device-provisioning/${deviceId}/cancel`,
        {},
    ),
    provisioningProgress: (deviceId) => apiClient.get(
        `/device-provisioning/${deviceId}`,
    ),
    provisioningHistory: (deviceId) => apiClient.get(
        `/device-provisioning/${deviceId}/history`,
    ),
    deviceAction: (deviceId, action, source) => apiClient.post(`/devices/${deviceId}/actions`, {
        action,
        source,
        parameters: {},
    }),
    enableDevice: (deviceId, source = "device_page") => apiClient.post(
        `/devices/${deviceId}/enable`,
        { source },
    ),
    disableDevice: (deviceId, source = "device_page") => apiClient.post(
        `/devices/${deviceId}/disable`,
        { source },
    ),
    controllerStatus: (deviceId) => apiClient.get(
        `/devices/${deviceId}/controller-status`,
    ),
    automations: () => apiClient.get("/automations"),
    updateAutomation: (automationId, enabled) => apiClient.patch(
        `/automations/${automationId}/state`,
        { enabled },
    ),
    history: (params) => apiClient.get("/history", { params }),
    sendAiMessage: (message) => apiClient.post("/ai/messages", {
        conversation_id: "web_mvp",
        message,
    }),
    settings: () => apiClient.get("/settings"),
    updateSettings: (settings) => apiClient.patch("/settings", settings),
    systemStatus: () => apiClient.get("/system-status"),
};
