<script setup>
import { computed, reactive, ref, watch } from "vue";

import { smartHomeService } from "../services/smartHomeService";


const emit = defineEmits(["close", "completed"]);

const deviceTypes = [
    { value: "relay_light", label: "繼電器設備", icon: "●" },
    { value: "sensor", label: "感測器設備", icon: "◇" },
    { value: "ir_device", label: "紅外線設備", icon: "❄" },
    { value: "other", label: "其他設備", icon: "+" },
];
const capabilityOptions = [
    { value: "switch", label: "開關" },
    { value: "dimmer", label: "亮度調整" },
    { value: "temperature_sensor", label: "溫度" },
    { value: "humidity_sensor", label: "濕度" },
    { value: "presence_sensor", label: "人體存在" },
    { value: "infrared_ac", label: "冷氣紅外線" },
    { value: "fan_speed", label: "風速" },
];

const step = ref(1);
const ports = ref([]);
const loadingPorts = ref(false);
const submitting = ref(false);
const error = ref("");
const progress = ref([]);
const draftDevice = ref(null);
const simulateFailure = ref(false);
const form = reactive({
    deviceType: "",
    capabilities: [],
    portKey: "",
    name: "",
    location: "",
    note: "",
    icon: "",
});

const canContinue = computed(() => {
    if (step.value === 1) return Boolean(form.deviceType);
    if (step.value === 2) return form.capabilities.length > 0;
    if (step.value === 3) return Boolean(form.portKey);
    if (step.value === 4) return Boolean(form.name.trim());
    return false;
});

watch(
    () => [form.deviceType, [...form.capabilities]],
    () => {
        form.portKey = "";
        if (form.deviceType && form.capabilities.length) loadCompatiblePorts();
    },
);

async function loadCompatiblePorts() {
    loadingPorts.value = true;
    error.value = "";
    try {
        const response = await smartHomeService.ports({
            status: "available",
            device_type: form.deviceType,
        });
        ports.value = response.data.filter((port) => (
            form.capabilities.every((item) => port.supported_capabilities.includes(item))
        ));
    } catch (requestError) {
        error.value = requestError.message;
    } finally {
        loadingPorts.value = false;
    }
}

function next() {
    if (step.value < 4 && canContinue.value) step.value += 1;
    else if (step.value === 4 && canContinue.value) provision();
}

async function provision() {
    if (draftDevice.value) {
        step.value = 5;
        return retry();
    }
    submitting.value = true;
    error.value = "";
    progress.value = [{ label: "正在驗證 Port", status: "running" }];
    try {
        const draft = await smartHomeService.createDeviceDraft({
            name: form.name.trim(),
            device_type: form.deviceType,
            capabilities: form.capabilities,
            port_key: form.portKey,
            connection_type: "wired",
            metadata: {
                location: form.location.trim() || "未設定",
                note: form.note.trim(),
                icon: form.icon.trim(),
            },
        });
        draftDevice.value = draft.data.device;
        step.value = 5;
        progress.value = [
            { label: "Port 驗證完成", status: "success" },
            { label: "正在建立 Skill reference", status: "running" },
        ];
        const tested = await smartHomeService.testProvisionedDevice(
            draftDevice.value.device_id,
            {
                simulate_test_failure: simulateFailure.value,
                port_key: form.portKey,
            },
        );
        draftDevice.value = tested.data.device;
        progress.value = [
            { label: "Port 驗證完成", status: "success" },
            { label: "Mock Skill reference 已建立", status: "success" },
            { label: "設備測試完成", status: "success" },
            { label: "正在註冊設備", status: "running" },
        ];
        const activated = await smartHomeService.activateProvisionedDevice(
            draftDevice.value.device_id,
        );
        draftDevice.value = activated.data.device;
        progress.value = [
            { label: "Port 驗證完成", status: "success" },
            { label: "Mock Skill reference 已建立", status: "success" },
            { label: "設備測試完成", status: "success" },
            { label: "設備已加入 Fixed Control Channel", status: "success" },
        ];
        emit("completed", draftDevice.value);
    } catch (requestError) {
        error.value = requestError.message;
        progress.value = [
            ...progress.value.filter((item) => item.status !== "running"),
            { label: "新增設備失敗", status: "failed" },
        ];
    } finally {
        submitting.value = false;
    }
}

async function retry() {
    if (!draftDevice.value) return provision();
    submitting.value = true;
    error.value = "";
    progress.value = [{ label: "重新驗證 Port", status: "running" }];
    try {
        const tested = await smartHomeService.testProvisionedDevice(
            draftDevice.value.device_id,
            { simulate_test_failure: simulateFailure.value },
        );
        const activated = await smartHomeService.activateProvisionedDevice(
            tested.data.device.device_id,
        );
        draftDevice.value = activated.data.device;
        progress.value = [
            { label: "重新測試成功", status: "success" },
            { label: "設備已加入 Fixed Control Channel", status: "success" },
        ];
        emit("completed", draftDevice.value);
    } catch (requestError) {
        error.value = requestError.message;
        progress.value = [{ label: "重新測試失敗", status: "failed" }];
    } finally {
        submitting.value = false;
    }
}

async function cancel() {
    if (draftDevice.value && draftDevice.value.provisioning_status !== "active") {
        try {
            await smartHomeService.cancelProvisioning(draftDevice.value.device_id);
        } catch (requestError) {
            error.value = requestError.message;
            return;
        }
    }
    emit("close");
}
</script>

<template>
    <div class="wizard-backdrop">
        <section class="wizard" role="dialog" aria-modal="true" aria-label="新增設備">
            <header class="wizard-header">
                <div>
                    <p class="eyebrow">Dynamic Device Channel</p>
                    <h2>新增設備</h2>
                </div>
                <button class="wizard-close" aria-label="關閉" :disabled="submitting" @click="cancel">×</button>
            </header>

            <ol class="wizard-steps" aria-label="新增設備進度">
                <li v-for="number in 5" :key="number" :class="{ active: step === number, done: step > number }">
                    <span>{{ number }}</span>
                    <small>{{ ["類型", "Capability", "Port", "資料", "測試"][number - 1] }}</small>
                </li>
            </ol>

            <div class="info-notice notice">
                目前使用模擬 ESP-Claw 測試，不會產生真正 Lua Skill 或修改 ESP32 Firmware。
            </div>
            <p v-if="error" class="wizard-error">{{ error }}</p>

            <div v-if="step === 1" class="wizard-options">
                <button
                    v-for="type in deviceTypes"
                    :key="type.value"
                    class="wizard-option"
                    :class="{ selected: form.deviceType === type.value }"
                    @click="form.deviceType = type.value"
                >
                    <strong>{{ type.icon }}</strong><span>{{ type.label }}</span>
                </button>
            </div>

            <div v-else-if="step === 2" class="wizard-checks">
                <label v-for="capability in capabilityOptions" :key="capability.value">
                    <input v-model="form.capabilities" type="checkbox" :value="capability.value">
                    <span>{{ capability.label }}</span>
                </label>
            </div>

            <div v-else-if="step === 3">
                <p class="wizard-help">只顯示相容且可用的邏輯 Port；實際 GPIO 由 Port Registry 管理。</p>
                <p v-if="loadingPorts">正在取得可用 Port…</p>
                <div v-else class="wizard-options">
                    <button
                        v-for="port in ports"
                        :key="port.port_key"
                        class="wizard-option"
                        :class="{ selected: form.portKey === port.port_key }"
                        @click="form.portKey = port.port_key"
                    >
                        <strong>PORT</strong><span>{{ port.display_name }}</span>
                    </button>
                </div>
                <p v-if="!loadingPorts && !ports.length" class="wizard-help">目前沒有相容且 available 的 Port。</p>
            </div>

            <div v-else-if="step === 4" class="wizard-form">
                <label>設備名稱<input v-model="form.name" required placeholder="例如：檯燈"></label>
                <label>位置（選填）<input v-model="form.location" placeholder="例如：書房"></label>
                <label>圖示或類型圖（選填）<input v-model="form.icon" placeholder="例如：lamp"></label>
                <label>備註（選填）<input v-model="form.note" placeholder="設備用途說明"></label>
                <label class="mock-failure-toggle">
                    <input v-model="simulateFailure" type="checkbox">
                    <span>開發測試：模擬 ESP-Claw 測試失敗</span>
                </label>
            </div>

            <div v-else class="wizard-progress">
                <div v-for="item in progress" :key="item.label" :class="`progress-${item.status}`">
                    <span>{{ item.status === "success" ? "✓" : item.status === "failed" ? "!" : "…" }}</span>
                    <strong>{{ item.label }}</strong>
                </div>
                <p v-if="draftDevice?.provisioning_status === 'active'" class="wizard-complete">
                    新增成功。日常控制將使用既有 Fixed Control Channel。
                </p>
            </div>

            <footer class="wizard-actions">
                <button v-if="step > 1 && step < 5" class="button secondary" :disabled="submitting" @click="step -= 1">上一步</button>
                <button v-if="step < 5" class="button primary" :disabled="!canContinue || submitting" @click="next">
                    {{ step === 4 ? "開始測試" : "下一步" }}
                </button>
                <button v-if="step === 5 && error" class="button secondary" :disabled="submitting" @click="step = 3">返回修改 Port</button>
                <button v-if="step === 5 && error" class="button primary" :disabled="submitting" @click="retry">重新測試</button>
                <button v-if="step === 5 && draftDevice?.provisioning_status === 'active'" class="button primary" @click="$emit('close')">完成</button>
                <button v-if="step === 5 && error" class="button secondary" :disabled="submitting" @click="cancel">取消新增</button>
            </footer>
        </section>
    </div>
</template>
