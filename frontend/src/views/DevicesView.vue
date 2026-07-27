<script setup>
import { computed, onMounted, ref } from "vue";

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
        devices.value = (await smartHomeService.devices()).data;
    } catch (requestError) {
        error.value = requestError.message;
    } finally {
        loading.value = false;
    }
}

async function toggleEnabled(device) {
    try {
        await smartHomeService.updateDevice(device.device_id, !device.enabled);
        success.value = `${device.name} 已${device.enabled ? "停用" : "啟用"}。`;
        await loadDevices();
    } catch (requestError) {
        error.value = requestError.message;
    }
}

async function executeAction() {
    const device = pendingAction.value;
    pendingAction.value = null;
    try {
        await smartHomeService.deviceAction(
            device.device_id,
            device.status === "on" ? "turn_off" : "turn_on",
        );
        success.value = `${device.name} Action 執行成功。`;
        await loadDevices();
    } catch (requestError) {
        error.value = requestError.message;
    }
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
        <label class="search-field">
            <span>搜尋</span>
            <input v-model="query" type="search" placeholder="名稱、Device ID 或位置">
        </label>
    </section>
    <div v-if="success" class="notice success-notice">{{ success }}</div>
    <PageState :loading="loading" :error="error" :empty="filteredDevices.length === 0" @retry="loadDevices">
        <section class="device-grid">
            <article v-for="device in filteredDevices" :key="device.device_id" class="device-card">
                <div class="device-card-top">
                    <span class="device-large-icon">{{ device.device_type === "ir_device" ? "❄" : "●" }}</span>
                    <StatusBadge :value="device.connection_status" />
                </div>
                <h3>{{ device.name }}</h3>
                <code>{{ device.device_id }}</code>
                <dl>
                    <div><dt>Type</dt><dd>{{ device.device_type }}</dd></div>
                    <div><dt>Location</dt><dd>{{ device.location }}</dd></div>
                    <div><dt>Status</dt><dd><StatusBadge :value="device.status" /></dd></div>
                </dl>
                <div class="capability-list">
                    <span v-for="capability in device.capabilities" :key="capability">{{ capability }}</span>
                </div>
                <div class="card-actions">
                    <button class="button secondary" @click="toggleEnabled(device)">
                        {{ device.enabled ? "Disable" : "Enable" }}
                    </button>
                    <button
                        class="button primary"
                        :disabled="!device.enabled || device.connection_status !== 'online'"
                        @click="pendingAction = device"
                    >
                        {{ device.status === "on" ? "關閉" : "開啟" }}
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
</template>
