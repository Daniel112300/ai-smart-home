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
    automation: (ruleId) => apiClient.get(`/automations/${ruleId}`),
    createAutomation: (payload) => apiClient.post("/automations", payload),
    replaceAutomation: (ruleId, payload) => apiClient.put(
        `/automations/${ruleId}`,
        payload,
    ),
    deleteAutomation: (ruleId) => apiClient.delete(`/automations/${ruleId}`),
    enableAutomation: (ruleId) => apiClient.post(`/automations/${ruleId}/enable`, {}),
    disableAutomation: (ruleId) => apiClient.post(`/automations/${ruleId}/disable`, {}),
    testAutomation: (ruleId) => apiClient.post(`/automations/${ruleId}/test`, {}),
    runAutomation: (ruleId) => apiClient.post(`/automations/${ruleId}/run`, {}),
    automationHistory: (ruleId, params = {}) => apiClient.get(
        `/automations/${ruleId}/history`,
        { params },
    ),
    automationExecutions: (params = {}) => apiClient.get(
        "/automation-executions",
        { params },
    ),
    automationEngineStatus: () => apiClient.get("/automation-engine/status"),
    evaluateAutomations: () => apiClient.post("/automation-engine/evaluate", {}),
    decisionContext: () => apiClient.get("/decision/context"),
    decisionRecommendation: () => apiClient.get("/decision/recommendation"),
    decisionBudget: () => apiClient.get("/decision/budget"),
    decisionEnvironment: () => apiClient.get("/decision/environment"),
    decisionWeather: () => apiClient.get("/decision/weather"),
    decisionSchedule: () => apiClient.get("/decision/schedule"),
    decisionHistory: (params = {}) => apiClient.get("/decision/history", { params }),
    updateAutomation: (automationId, enabled) => apiClient.patch(
        `/automations/${automationId}/state`,
        { enabled },
    ),
    history: (params) => apiClient.get("/history", { params }),
    sendAiMessage: (message, sessionId = null) => apiClient.post("/ai/chat", {
        input_type: "text",
        message,
        session_id: sessionId,
    }),
    aiSessions: () => apiClient.get("/ai/sessions"),
    createAiSession: (title = "新對話") => apiClient.post("/ai/sessions", { title }),
    aiMessages: (sessionId) => apiClient.get(`/ai/sessions/${sessionId}/messages`),
    pendingAiActions: (sessionId = null) => apiClient.get(
        "/ai/actions/pending",
        { params: sessionId ? { session_id: sessionId } : {} },
    ),
    confirmAiAction: (actionId) => apiClient.post(`/ai/actions/${actionId}/confirm`, {}),
    rejectAiAction: (actionId) => apiClient.post(`/ai/actions/${actionId}/reject`, {}),
    settings: () => apiClient.get("/settings"),
    updateSettings: (settings) => apiClient.patch("/settings", settings),
    energySettings: () => apiClient.get("/settings/energy"),
    updateEnergySettings: (settings) => apiClient.put("/settings/energy", settings),
    comfortSettings: () => apiClient.get("/settings/comfort"),
    updateComfortSettings: (settings) => apiClient.put("/settings/comfort", settings),
    calendarToday: () => apiClient.get("/calendar/today"),
    calendarAuthUrl: () => apiClient.get("/calendar/auth-url"),
    weatherCurrent: () => apiClient.get("/weather/current"),
    providerStatus: () => apiClient.get("/provider/status"),
    systemStatus: () => apiClient.get("/system-status"),
};
