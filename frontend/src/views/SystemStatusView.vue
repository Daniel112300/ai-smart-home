<script setup>
import { computed, onMounted, ref } from "vue";

import PageState from "../components/PageState.vue";
import StatusBadge from "../components/StatusBadge.vue";
import { smartHomeService } from "../services/smartHomeService";
import { formatTaipeiTime } from "../utils/dateTime";


const status = ref({});
const loading = ref(true);
const error = ref("");

const services = computed(() => [
    { key: "flask_backend", name: "Flask Backend", detail: "REST API 與 Service Layer" },
    { key: "mysql", name: "MySQL 8", detail: "正式持久化 Database" },
    { key: "raspberry_pi", name: "Raspberry Pi 5", detail: "最終部署目標" },
    { key: "esp32_s3", name: "ESP32 Controller", detail: "Fixed Control Channel" },
    { key: "sensor_hub", name: "Sensor Hub", detail: "Telemetry Poll／Push Pipeline" },
    { key: "automation_engine", name: "Automation Engine", detail: "Rule Evaluation 與 Scheduler" },
    { key: "esp_claw", name: "ESP-Claw", detail: "Dynamic Device Channel" },
    { key: "ai_service", name: "AI Service", detail: "目前使用 Mock AI" },
]);

async function loadStatus() {
    loading.value = true;
    error.value = "";
    try {
        status.value = (await smartHomeService.systemStatus()).data;
    } catch (requestError) {
        error.value = requestError.message;
    } finally {
        loading.value = false;
    }
}

onMounted(loadStatus);
</script>

<template>
    <section class="page-intro">
        <div>
            <p class="eyebrow">Health Check</p>
            <h2>System Status</h2>
            <p>真實 Flask Health Check 與 Mock Edge Service 狀態的統一檢視。</p>
        </div>
        <button class="button secondary" @click="loadStatus">重新檢查</button>
    </section>
    <PageState :loading="loading" :error="error" @retry="loadStatus">
        <div v-if="status.demo_mode" class="notice info-notice">
            目前為展示模式：MySQL、ESP32-S3、ESP-Claw 與 AI Service 不代表實際硬體已連線。
        </div>
        <section class="status-grid">
            <article v-for="service in services" :key="service.key" class="status-card">
                <div class="service-icon">{{ service.name.slice(0, 2) }}</div>
                <div>
                    <h3>{{ service.name }}</h3>
                    <p>{{ service.detail }}</p>
                    <p v-if="service.key === 'esp32_s3' && status.esp32_controller">
                        Last Checked：{{ formatTaipeiTime(status.esp32_controller.last_checked) }}
                        · {{ status.esp32_controller.response_time_ms ?? "—" }} ms
                    </p>
                    <template v-if="service.key === 'sensor_hub' && status.sensor_hub">
                        <p>
                            Mode：{{ status.sensor_hub.mode === "mock" ? "Mock" : "ESP32" }}
                            · Last Seen：{{ formatTaipeiTime(status.sensor_hub.last_seen_at) }}
                            · {{ status.sensor_hub.response_time_ms ?? "—" }} ms
                        </p>
                        <p>
                            Firmware：{{ status.sensor_hub.firmware_version || "—" }}
                            · RSSI：{{ status.sensor_hub.wifi_rssi ?? "—" }}
                            · Free Heap：{{ status.sensor_hub.free_heap ?? "—" }}
                        </p>
                        <p>
                            Sensors：{{ status.sensor_hub.sensor_count }}
                            · Stale：{{ status.sensor_hub.stale_sensor_count }}
                            · Invalid：{{ status.sensor_hub.invalid_sensor_count }}
                        </p>
                    </template>
                    <template v-if="service.key === 'automation_engine' && status.automation_engine">
                        <p>
                            Last Evaluation：{{ formatTaipeiTime(status.automation_engine.last_evaluation_at) }}
                            · Scheduler：{{ status.automation_engine.scheduler_status }}
                        </p>
                        <p>
                            Last Success：{{ formatTaipeiTime(status.automation_engine.last_successful_run_at) }}
                            · Last Failure：{{ formatTaipeiTime(status.automation_engine.last_failed_run_at) }}
                        </p>
                        <p>
                            Active Rules：{{ status.automation_engine.active_rule_count }}
                            · Running：{{ status.automation_engine.running_execution_count }}
                            · Interval：{{ status.automation_engine.evaluation_interval_seconds }} 秒
                        </p>
                    </template>
                </div>
                <StatusBadge :value="service.key === 'sensor_hub' ? status.sensor_hub?.status || 'unknown' : service.key === 'automation_engine' ? status.automation_engine?.status || 'unknown' : status[service.key] || 'offline'" />
            </article>
        </section>
    </PageState>
</template>
