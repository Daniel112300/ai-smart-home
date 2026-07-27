import apiClient from "../api/client";


export const smartHomeService = {
    dashboard: () => apiClient.get("/dashboard"),
    devices: () => apiClient.get("/devices"),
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
