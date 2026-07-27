<script setup>
import { onMounted, ref } from "vue";

import ConfirmDialog from "../components/ConfirmDialog.vue";
import PageState from "../components/PageState.vue";
import StatusBadge from "../components/StatusBadge.vue";
import { smartHomeService } from "../services/smartHomeService";
import { formatTaipeiTime } from "../utils/dateTime";


const dashboard = ref(null);
const loading = ref(true);
const error = ref("");
const success = ref("");
const pendingDevice = ref(null);
const controllingDeviceId = ref("");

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
        dashboard.value = (await smartHomeService.dashboard()).data;
    } catch (requestError) {
        error.value = requestError.message;
    } finally {
        loading.value = false;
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

onMounted(loadDashboard);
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
                <span>System Mode</span>
                <StatusBadge :value="dashboard.system_mode" />
            </div>
        </section>

        <section class="metric-grid">
            <article class="metric-card temperature">
                <span class="metric-icon">°</span>
                <p>室內溫度</p>
                <strong>{{ formatTemperature(dashboard.sensors.temperature?.value) }}<small> °C</small></strong>
                <span>舒適範圍以上</span>
            </article>
            <article class="metric-card humidity">
                <span class="metric-icon">◌</span>
                <p>室內濕度</p>
                <strong>{{ formatHumidity(dashboard.sensors.humidity?.value) }}<small> %</small></strong>
                <span>目前環境讀值</span>
            </article>
            <article class="metric-card presence">
                <span class="metric-icon">◎</span>
                <p>人體存在</p>
                <strong>{{ dashboard.sensors.presence?.value ? "有人" : "無人" }}</strong>
                <span>Presence Sensor</span>
            </article>
            <article class="metric-card">
                <span class="metric-icon">⌁</span>
                <p>已連線 Device</p>
                <strong>{{ dashboard.connected_device_count }}<small>/ {{ dashboard.device_count }}</small></strong>
                <span>Fixed Control Channel</span>
            </article>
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
