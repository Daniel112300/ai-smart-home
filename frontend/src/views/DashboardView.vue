<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from "vue";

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

const isMockEnvironment = computed(() => (
    String(environment.value?.source || "").toLowerCase().includes("mock")
));

const showCalendar = computed(() => (
    dashboard.value?.calendar?.provider
    && dashboard.value.calendar.provider !== "mock"
));

const aiSuggestion = computed(() => {
    const temperature = formatTemperature(environment.value?.temperature?.value);
    const humidity = formatHumidity(environment.value?.humidity?.value);
    const occupied = environment.value?.presence?.value;
    const warning = dashboard.value?.weather?.heat_warning;
    const comfortScore = dashboard.value?.decision?.comfort_score;
    const comfortable = comfortScore == null || comfortScore >= 70;
    const recommendation = warning
        ? "今日有高溫警示，建議留意室溫並適時開啟冷氣。"
        : comfortable
            ? "目前環境舒適，暫時不需要調整設備。"
            : "目前舒適度較低，建議調整冷氣或風扇。";
    return `目前室內溫度 ${temperature}°C、濕度 ${humidity}%，`
        + `${occupied ? "偵測到家中有人" : "目前家中無人"}，${recommendation}`;
});

function sensorStatus(item) {
    return isMockEnvironment.value ? "mock" : item?.status || "unknown";
}

function weatherText(condition) {
    return {
        partly_cloudy: "局部多雲",
        sunny: "晴朗",
        cloudy: "多雲",
        rainy: "有雨",
    }[condition] || condition || "資料更新中";
}

function historyMessage(entry) {
    if (entry.history_type !== "device_control") return entry.message;
    const device = dashboard.value?.quick_devices?.find(
        (item) => item.device_id === entry.device_id,
    );
    const name = device?.name || entry.device_id || "設備";
    const verb = entry.action === "turn_off" ? "關閉"
        : entry.action === "turn_on" ? "開啟" : "更新";
    return `${name}${verb}${entry.result === "success" ? "成功" : "失敗"}。`;
}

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
        const dashboardResponse = await smartHomeService.dashboard();
        dashboard.value = dashboardResponse.data;
        environment.value = {
            ...dashboardResponse.data.sensors,
            environment_status: dashboardResponse.data.environment_status,
            source: dashboardResponse.data.sensor_source,
            last_updated: dashboardResponse.data.sensor_last_updated,
            gateway: dashboardResponse.data.sensor_gateway,
        };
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
            success.value = `${device.name} 模擬控制成功。`;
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
                <p>AI 持續監測家中環境，並提供智慧控制建議。</p>
            </div>
            <div class="hero-mode">
                <span class="status-badge status-neutral">{{ environment?.source || "Sensor Data" }}</span>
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
                <p>今日可用預算</p>
                <strong>{{ dashboard.energy?.today_budget ?? "—" }}</strong>
                <span>今日剩餘 {{ dashboard.energy?.today_remaining ?? "—" }} 元</span>
            </article>
            <article v-if="showCalendar" class="metric-card">
                <span class="metric-icon">C</span>
                <p>下一個行程</p>
                <strong>{{ dashboard.calendar?.next_event?.title || "尚無行程" }}</strong>
                <span>{{ dashboard.calendar?.today_status || "行程資料更新中" }}</span>
            </article>
            <article class="metric-card">
                <span class="metric-icon">W</span>
                <p>目前天氣</p>
                <strong>{{ dashboard.weather?.temperature ?? "—" }}<small> °C</small></strong>
                <span>{{ weatherText(dashboard.weather?.condition) }}</span>
            </article>
            <article v-if="dashboard.weather?.heat_warning" class="metric-card temperature">
                <span class="metric-icon">!</span>
                <p>高溫警示</p>
                <strong>高溫警示</strong>
                <span>體感 {{ dashboard.weather?.feels_like ?? "—" }} °C</span>
            </article>
            <article class="metric-card temperature">
                <span class="metric-icon">°</span>
                <p>室內溫度</p>
                <strong>{{ formatTemperature(environment?.temperature?.value) }}<small> °C</small></strong>
                <span>
                    <StatusBadge :value="sensorStatus(environment?.temperature)" />
                    {{ formatTaipeiTime(environment?.temperature?.measured_at) }}
                </span>
            </article>
            <article class="metric-card humidity">
                <span class="metric-icon">◌</span>
                <p>室內濕度</p>
                <strong>{{ formatHumidity(environment?.humidity?.value) }}<small> %</small></strong>
                <span>
                    <StatusBadge :value="sensorStatus(environment?.humidity)" />
                    {{ formatTaipeiTime(environment?.humidity?.measured_at) }}
                </span>
            </article>
            <article class="metric-card presence">
                <span class="metric-icon">◎</span>
                <p>人體存在</p>
                <strong>{{ environment?.presence ? environment.presence.value ? "有人" : "無人" : "—" }}</strong>
                <span>
                    <StatusBadge :value="sensorStatus(environment?.presence)" />
                    {{ formatTaipeiTime(environment?.presence?.measured_at) }}
                </span>
            </article>
            <article class="metric-card">
                <span class="metric-icon">⌁</span>
                <p>已連接設備</p>
                <strong>{{ dashboard.connected_device_count }}<small> 台</small></strong>
                <span>目前可控制設備</span>
            </article>
            <article class="metric-card">
                <span class="metric-icon">↻</span>
                <p>自動化規則</p>
                <strong>{{ dashboard.automation?.active_count || 0 }}</strong>
                <span>{{ dashboard.automation?.active_count
                    ? `目前運行 ${dashboard.automation.active_count} 條`
                    : "尚未啟用規則" }}</span>
            </article>
        </section>

        <section class="panel decision-summary">
            <div class="section-heading">
                <div>
                    <p class="eyebrow">AI 智慧建議</p>
                    <h2>居家環境建議</h2>
                </div>
                <strong>建議信心度：{{ Math.round((dashboard.decision?.confidence || 0) * 100) }}%</strong>
            </div>
            <p>{{ aiSuggestion }}</p>
        </section>

        <div class="two-column">
            <section class="panel">
                <div class="section-heading">
                    <div>
                        <p class="eyebrow">設備控制</p>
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
                            <small>{{ device.location }}</small>
                        </span>
                        <StatusBadge :value="device.status" />
                    </button>
                </div>
            </section>

            <section class="panel">
                <div class="section-heading">
                    <div>
                        <p class="eyebrow">控制紀錄</p>
                        <h2>最近活動</h2>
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
                            <strong>{{ historyMessage(entry) }}</strong>
                            <small>{{ formatTaipeiTime(entry.created_at) }}</small>
                        </div>
                        <StatusBadge :value="entry.status" />
                    </article>
                </div>
            </section>
        </div>
        <ConfirmDialog
            :open="Boolean(pendingDevice)"
            title="確認設備操作"
            :message="pendingDevice ? `確定要${pendingDevice.status === 'on' ? '關閉' : '開啟'}${pendingDevice.name}嗎？` : ''"
            @cancel="pendingDevice = null"
            @confirm="controlDevice"
        />
    </PageState>
</template>
