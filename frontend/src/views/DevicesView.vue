<script setup>
import { computed, onMounted, ref } from "vue";

import AddDeviceWizard from "../components/AddDeviceWizard.vue";
import ConfirmDialog from "../components/ConfirmDialog.vue";
import PageState from "../components/PageState.vue";
import StatusBadge from "../components/StatusBadge.vue";
import { smartHomeService } from "../services/smartHomeService";


const devices = ref([]);
const loading = ref(true);
const error = ref("");
const success = ref("");
const query = ref("");
const pendingAction = ref(null);
const pendingDisable = ref(null);
const busyDeviceId = ref("");
const wizardOpen = ref(false);

const filteredDevices = computed(() => {
    const keyword = query.value.toLowerCase();
    return devices.value.filter((device) => (
        device.name.toLowerCase().includes(keyword)
        || device.device_id.includes(keyword)
        || device.location.toLowerCase().includes(keyword)
    ));
});

async function loadDevices() {
    loading.value = true;
    error.value = "";
    try {
        devices.value = (await smartHomeService.deviceRegistry()).data;
    } catch (requestError) {
        error.value = requestError.message;
    } finally {
        loading.value = false;
    }
}

async function handleProvisioned() {
    success.value = "Device 新增成功，已加入 Fixed Control Channel。";
    await loadDevices();
}

async function toggleEnabled(device) {
    if (device.enabled) {
        pendingDisable.value = device;
        return;
    }
    await setEnabled(device, true);
}

async function setEnabled(device, enabled) {
    busyDeviceId.value = device.device_id;
    error.value = "";
    success.value = "";
    try {
        const response = enabled
            ? await smartHomeService.enableDevice(device.device_id)
            : await smartHomeService.disableDevice(device.device_id);
        success.value = response.message;
        await loadDevices();
    } catch (requestError) {
        error.value = requestError.message;
    } finally {
        busyDeviceId.value = "";
    }
}

async function executeAction() {
    const device = pendingAction.value;
    pendingAction.value = null;
    busyDeviceId.value = device.device_id;
    error.value = "";
    success.value = "";
    try {
        const response = await smartHomeService.deviceAction(
            device.device_id,
            device.status === "on" ? "turn_off" : "turn_on",
            "device_page",
        );
        if (response.data.adapter === "esp32_http" && !response.data.simulated) {
            success.value = `${device.name} ESP32 真實控制成功。`;
        } else if (response.data.adapter === "esp32_http") {
            success.value = response.message;
        } else {
            success.value = `${device.name} Mock 模擬控制成功。`;
        }
        await loadDevices();
    } catch (requestError) {
        error.value = requestError.message;
    } finally {
        busyDeviceId.value = "";
    }
}

async function confirmDisable() {
    const device = pendingDisable.value;
    pendingDisable.value = null;
    await setEnabled(device, false);
}

onMounted(loadDevices);
</script>

<template>
    <section class="page-intro">
        <div>
            <p class="eyebrow">Fixed Device</p>
            <h2>Device 管理</h2>
            <p>查看已註冊 Device 的 State、Capability 與連線狀態。</p>
        </div>
        <div class="device-page-tools">
            <label class="search-field">
                <span>搜尋</span>
                <input v-model="query" type="search" placeholder="名稱、Device ID 或位置">
            </label>
            <button class="button primary" @click="wizardOpen = true">新增設備</button>
        </div>
    </section>
    <div v-if="success" class="notice success-notice">{{ success }}</div>
    <PageState :loading="loading" :error="error" :empty="filteredDevices.length === 0" @retry="loadDevices">
        <section class="device-grid">
            <article v-for="device in filteredDevices" :key="device.device_id" class="device-card">
                <div class="device-card-top">
                    <span class="device-large-icon">{{ device.device_type === "ir_device" ? "❄" : "●" }}</span>
                    <StatusBadge :value="device.connection_status || 'unknown'" />
                </div>
                <h3>{{ device.name }}</h3>
                <code>{{ device.device_id }}</code>
                <dl>
                    <div><dt>Type</dt><dd>{{ device.device_type }}</dd></div>
                    <div><dt>Location</dt><dd>{{ device.location }}</dd></div>
                    <div><dt>Port</dt><dd>{{ device.port_key || "未配置" }}</dd></div>
                    <div><dt>Adapter</dt><dd>{{ device.adapter_type === "esp32_http" ? "ESP32 HTTP" : "Mock" }}</dd></div>
                    <div><dt>Provisioning Source</dt><dd>{{ device.provisioning_source }}</dd></div>
                    <div><dt>Provisioning Status</dt><dd><StatusBadge :value="device.provisioning_status" /></dd></div>
                    <div><dt>Connection</dt><dd><StatusBadge :value="device.connection_status || 'unknown'" /></dd></div>
                    <div><dt>Enabled</dt><dd>{{ device.enabled ? "Yes" : "No" }}</dd></div>
                    <div><dt>Current State</dt><dd><StatusBadge :value="device.current_state || device.status" /></dd></div>
                </dl>
                <div class="capability-list">
                    <span v-for="capability in device.capabilities" :key="capability">{{ capability }}</span>
                </div>
                <div class="card-actions">
                    <button
                        class="button secondary"
                        :disabled="device.provisioning_status !== 'active' || Boolean(busyDeviceId)"
                        @click="toggleEnabled(device)"
                    >
                        {{ busyDeviceId === device.device_id ? "處理中…" : device.enabled ? "Disable" : "Enable" }}
                    </button>
                    <button
                        class="button primary"
                        :disabled="device.provisioning_status !== 'active' || !device.enabled || Boolean(busyDeviceId)"
                        @click="pendingAction = device"
                    >
                        {{ busyDeviceId === device.device_id ? "控制中…" : device.status === "on" ? "關閉" : "開啟" }}
                    </button>
                </div>
            </article>
        </section>
    </PageState>
    <ConfirmDialog
        :open="Boolean(pendingAction)"
        title="確認控制 Device"
        :message="pendingAction ? `此操作將${pendingAction.status === 'on' ? '關閉' : '開啟'}${pendingAction.name}。` : ''"
        @cancel="pendingAction = null"
        @confirm="executeAction"
    />
    <ConfirmDialog
        :open="Boolean(pendingDisable)"
        title="確認停用 Device"
        :message="pendingDisable ? `停用後將無法控制${pendingDisable.name}，確定要繼續嗎？` : ''"
        @cancel="pendingDisable = null"
        @confirm="confirmDisable"
    />
    <AddDeviceWizard
        v-if="wizardOpen"
        @close="wizardOpen = false"
        @completed="handleProvisioned"
    />
</template>
