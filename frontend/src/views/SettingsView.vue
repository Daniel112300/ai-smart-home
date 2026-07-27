<script setup>
import { onMounted, reactive, ref } from "vue";

import PageState from "../components/PageState.vue";
import StatusBadge from "../components/StatusBadge.vue";
import { apiBaseUrl } from "../api/client";
import { smartHomeService } from "../services/smartHomeService";


const settings = reactive({
    system_mode: "auto",
    temperature_threshold: 26,
    language: "zh-TW",
    authentication: "待確認",
    notifications: "待確認",
});
const mysqlStatus = ref("unknown");
const loading = ref(true);
const saving = ref(false);
const error = ref("");
const success = ref("");

async function loadSettings() {
    loading.value = true;
    error.value = "";
    try {
        const [settingsResponse, statusResponse] = await Promise.all([
            smartHomeService.settings(),
            smartHomeService.systemStatus(),
        ]);
        Object.assign(settings, settingsResponse.data);
        mysqlStatus.value = statusResponse.data.mysql;
    } catch (requestError) {
        error.value = requestError.message;
    } finally {
        loading.value = false;
    }
}

async function saveSettings() {
    saving.value = true;
    error.value = "";
    try {
        const response = await smartHomeService.updateSettings({
            system_mode: settings.system_mode,
            temperature_threshold: Number(settings.temperature_threshold),
            language: settings.language,
        });
        Object.assign(settings, response.data);
        success.value = "System Preference 已儲存。";
    } catch (requestError) {
        error.value = requestError.message;
    } finally {
        saving.value = false;
    }
}

onMounted(loadSettings);
</script>

<template>
    <PageState :loading="loading" :error="error" @retry="loadSettings">
        <div v-if="success" class="notice success-notice">{{ success }}</div>
        <form class="settings-grid" @submit.prevent="saveSettings">
            <section class="panel">
                <p class="eyebrow">System Preference</p>
                <h2>系統偏好設定</h2>
                <div class="form-grid">
                    <label>Temperature Threshold
                        <div class="input-suffix"><input v-model="settings.temperature_threshold" type="number" min="16" max="35" step="0.5"><span>°C</span></div>
                    </label>
                    <label>System Mode
                        <select v-model="settings.system_mode"><option value="auto">Auto</option><option value="manual">Manual</option></select>
                    </label>
                    <label>Language
                        <select v-model="settings.language"><option value="zh-TW">繁體中文</option></select>
                    </label>
                </div>
                <button class="button primary" :disabled="saving">{{ saving ? "儲存中…" : "儲存設定" }}</button>
            </section>
            <section class="panel">
                <p class="eyebrow">Connection</p>
                <h2>系統連線</h2>
                <dl class="settings-list">
                    <div><dt>MySQL Connection</dt><dd><StatusBadge :value="mysqlStatus" /></dd></div>
                    <div><dt>API Base URL</dt><dd><code>{{ apiBaseUrl }}</code></dd></div>
                    <div><dt>Authentication</dt><dd>{{ settings.authentication }}</dd></div>
                    <div><dt>Notifications</dt><dd>{{ settings.notifications }}</dd></div>
                </dl>
            </section>
        </form>
    </PageState>
</template>
