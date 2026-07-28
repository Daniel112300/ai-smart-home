<script setup>
import { onBeforeUnmount, onMounted, ref } from "vue";

import ConfirmDialog from "../components/ConfirmDialog.vue";
import PageState from "../components/PageState.vue";
import StatusBadge from "../components/StatusBadge.vue";
import { smartHomeService } from "../services/smartHomeService";
import { formatTaipeiTime } from "../utils/dateTime";


const dashboard = ref(null);
const environment = ref(null);
const loading = ref(true);
const error = ref("");
const sensorError = ref("");
const sensorRefreshing = ref(false);
const success = ref("");
const pendingDevice = ref(null);
const controllingDeviceId = ref("");
const sensorRefreshInterval = Number.parseInt(
    import.meta.env.VITE_SENSOR_REFRESH_INTERVAL_MS || "15000",
    10,
);
let sensorTimer;

function formatTemperature(value) {
    const parsed = Number.parseFloat(value);
    return Number.isFinite(parsed) ? parsed.toFixed(1) : "—";
}

function formatHumidity(value) {
    const parsed = Number.parseFloat(value);
    return Number.isFinite(parsed) ? Math.round(parsed).toString() : "—";
}

async function loadDashboard() {
    loading.value = true;
    error.value = "";
    try {
        const [dashboardResponse, environmentResponse] = await Promise.all([
            smartHomeService.dashboard(),
            smartHomeService.environmentLatest(),
        ]);
        dashboard.value = dashboardResponse.data;
        environment.value = environmentResponse.data;
    } catch (requestError) {
        error.value = requestError.message;
    } finally {
        loading.value = false;
    }
}

async function refreshSensors(manual = false) {
    if (sensorRefreshing.value) return;
    sensorRefreshing.value = true;
    try {
        environment.value = (await smartHomeService.environmentLatest()).data;
        sensorError.value = "";
    } catch (_requestError) {
        sensorError.value = "暫時無法更新感測資料，將保留上次有效讀值。";
    } finally {
        sensorRefreshing.value = false;
    }
    if (manual && !sensorError.value) {
        success.value = "環境資料已更新。";
    }
}

async function controlDevice() {
    const device = pendingDevice.value;
    pendingDevice.value = null;
    controllingDeviceId.value = device.device_id;
    error.value = "";
    success.value = "";
    try {
        const action = device.status === "on" ? "turn_off" : "turn_on";
        const response = await smartHomeService.deviceAction(
            device.device_id,
            action,
            "dashboard",
        );
        if (response.data.adapter === "esp32_http" && !response.data.simulated) {
            success.value = `${device.name} ESP32 真實控制成功。`;
        } else if (response.data.adapter === "esp32_http") {
            success.value = response.message;
        } else {
            success.value = `${device.name} Mock 模擬控制成功。`;
        }
        await loadDashboard();
    } catch (requestError) {
        error.value = requestError.message;
    } finally {
        controllingDeviceId.value = "";
    }
}

onMounted(async () => {
    await loadDashboard();
    sensorTimer = window.setInterval(refreshSensors, sensorRefreshInterval);
});

onBeforeUnmount(() => {
    if (sensorTimer) window.clearInterval(sensorTimer);
    sensorTimer = undefined;
});
</script>

<template>
    <PageState :loading="loading" :error="error" @retry="loadDashboard">
        <div v-if="success" class="notice success-notice">{{ success }}</div>
        <section class="hero-panel">
            <div>
                <p class="eyebrow">居家環境摘要</p>
                <h2>早安，家中狀態一切正常</h2>
                <p>感測資料與 Device State 由 Flask Backend 統一提供。</p>
            </div>
            <div class="hero-mode">
                <span>{{ environment?.source || "Sensor Data" }}</span>
                <StatusBadge :value="environment?.environment_status || 'unknown'" />
                <button class="button secondary" :disabled="sensorRefreshing" @click="refreshSensors(true)">
                    {{ sensorRefreshing ? "更新中…" : "手動更新" }}
                </button>
            </div>
        </section>

        <div v-if="sensorError" class="notice info-notice">{{ sensorError }}</div>
        <div v-if="!environment?.temperature && !environment?.humidity && !environment?.presence" class="notice info-notice">
            尚未收到感測資料
        </div>

        <section class="metric-grid">
            <article class="metric-card">
                <span class="metric-icon">$</span>
                <p>Today's Budget</p>
                <strong>{{ dashboard.energy?.today_budget ?? "—" }}</strong>
                <span>Remaining {{ dashboard.energy?.today_remaining ?? "—" }}</span>
            </article>
            <article class="metric-card">
                <span class="metric-icon">C</span>
                <p>Next Calendar Event</p>
                <strong>{{ dashboard.calendar?.next_event?.title || "尚無行程" }}</strong>
                <span>{{ dashboard.calendar?.today_status || "unknown" }} · {{ dashboard.calendar?.provider }}</span>
            </article>
            <article class="metric-card">
                <span class="metric-icon">W</span>
                <p>Current Weather</p>
                <strong>{{ dashboard.weather?.temperature ?? "—" }}<small> °C</small></strong>
                <span>{{ dashboard.weather?.condition || "unknown" }} · {{ dashboard.weather?.provider }}</span>
            </article>
            <article v-if="dashboard.weather?.heat_warning" class="metric-card temperature">
                <span class="metric-icon">!</span>
                <p>Heat Warning</p>
                <strong>高溫警示</strong>
                <span>體感 {{ dashboard.weather?.feels_like ?? "—" }} °C</span>
            </article>
            <article class="metric-card temperature">
                <span class="metric-icon">°</span>
                <p>室內溫度</p>
                <strong>{{ formatTemperature(environment?.temperature?.value) }}<small> °C</small></strong>
                <span>
                    <StatusBadge :value="environment?.temperature?.status || 'unknown'" />
                    {{ formatTaipeiTime(environment?.temperature?.measured_at) }}
                </span>
            </article>
            <article class="metric-card humidity">
                <span class="metric-icon">◌</span>
                <p>室內濕度</p>
                <strong>{{ formatHumidity(environment?.humidity?.value) }}<small> %</small></strong>
                <span>
                    <StatusBadge :value="environment?.humidity?.status || 'unknown'" />
                    {{ formatTaipeiTime(environment?.humidity?.measured_at) }}
                </span>
            </article>
            <article class="metric-card presence">
                <span class="metric-icon">◎</span>
                <p>人體存在</p>
                <strong>{{ environment?.presence ? environment.presence.value ? "有人" : "無人" : "—" }}</strong>
                <span>
                    <StatusBadge :value="environment?.presence?.status || 'unknown'" />
                    {{ formatTaipeiTime(environment?.presence?.measured_at) }}
                </span>
            </article>
            <article class="metric-card">
                <span class="metric-icon">⌁</span>
                <p>已連線 Device</p>
                <strong>{{ dashboard.connected_device_count }}<small>/ {{ dashboard.device_count }}</small></strong>
                <span>Fixed Control Channel</span>
            </article>
            <article class="metric-card">
                <span class="metric-icon">↻</span>
                <p>Active Automation</p>
                <strong>{{ dashboard.automation?.active_count || 0 }}</strong>
                <span>
                    <StatusBadge :value="dashboard.automation?.engine_status || 'unknown'" />
                    {{ formatTaipeiTime(dashboard.automation?.last_evaluation_at) }}
                </span>
            </article>
        </section>

        <section class="panel decision-summary">
            <div class="section-heading">
                <div>
                    <p class="eyebrow">Decision Summary · Mock</p>
                    <h2>{{ dashboard.decision?.recommendation }}</h2>
                </div>
                <strong>{{ Math.round((dashboard.decision?.confidence || 0) * 100) }}%</strong>
            </div>
            <p>{{ dashboard.decision?.explanation }}</p>
            <div class="decision-facts">
                <span>Comfort Score：{{ dashboard.decision?.comfort_score ?? "—" }}</span>
                <span>Energy：{{ dashboard.decision?.energy_status || "unknown" }}</span>
                <span>{{ formatTaipeiTime(dashboard.decision?.created_at) }}</span>
            </div>
        </section>

        <div class="two-column">
            <section class="panel">
                <div class="section-heading">
                    <div>
                        <p class="eyebrow">Quick Control</p>
                        <h2>快速控制</h2>
                    </div>
                    <RouterLink to="/devices" class="text-link">查看全部</RouterLink>
                </div>
                <div class="quick-grid">
                    <button
                        v-for="device in dashboard.quick_devices"
                        :key="device.device_id"
                        class="quick-device"
                        :disabled="!device.enabled || Boolean(controllingDeviceId)"
                        @click="pendingDevice = device"
                    >
                        <span class="device-symbol">{{ device.device_type === "ir_device" ? "❄" : "●" }}</span>
                        <span>
                            <strong>{{ controllingDeviceId === device.device_id ? "控制中…" : device.name }}</strong>
                            <small>{{ device.location }} · {{ device.adapter_type === "esp32_http" ? "ESP32 HTTP" : "Mock" }}</small>
                        </span>
                        <StatusBadge :value="device.status" />
                    </button>
                </div>
            </section>

            <section class="panel">
                <div class="section-heading">
                    <div>
                        <p class="eyebrow">Recent Activity</p>
                        <h2>最近控制紀錄</h2>
                    </div>
                    <RouterLink to="/history" class="text-link">完整紀錄</RouterLink>
                </div>
                <div class="activity-list">
                    <div v-if="dashboard.recent_history.length === 0" class="compact-empty">
                        尚無控制紀錄
                    </div>
                    <article v-for="entry in dashboard.recent_history" :key="`${entry.created_at}-${entry.message}`">
                        <span class="activity-dot"></span>
                        <div>
                            <strong>{{ entry.message }}</strong>
                            <small>{{ formatTaipeiTime(entry.created_at) }}</small>
                        </div>
                        <StatusBadge :value="entry.status" />
                    </article>
                </div>
            </section>
        </div>
        <ConfirmDialog
            :open="Boolean(pendingDevice)"
            title="確認 Device Action"
            :message="pendingDevice ? `確定要${pendingDevice.status === 'on' ? '關閉' : '開啟'}${pendingDevice.name}嗎？` : ''"
            @cancel="pendingDevice = null"
            @confirm="controlDevice"
        />
    </PageState>
</template>
