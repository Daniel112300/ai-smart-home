import apiClient from "../api/client";


export const smartHomeService = {
    dashboard: () => apiClient.get("/dashboard"),
    devices: () => apiClient.get("/devices"),
    deviceAction: (deviceId, action) => apiClient.post(`/devices/${deviceId}/actions`, {
        action,
        parameters: {},
    }),
    updateDevice: (deviceId, enabled) => apiClient.patch(`/devices/${deviceId}`, { enabled }),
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
