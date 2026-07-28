<script setup>
import { computed, onMounted, ref } from "vue";

import ConfirmDialog from "../components/ConfirmDialog.vue";
import PageState from "../components/PageState.vue";
import StatusBadge from "../components/StatusBadge.vue";
import { smartHomeService } from "../services/smartHomeService";
import { formatTaipeiTime } from "../utils/dateTime";


const rules = ref([]);
const devices = ref([]);
const engine = ref({});
const loading = ref(true);
const saving = ref(false);
const error = ref("");
const success = ref("");
const editorOpen = ref(false);
const editId = ref(null);
const deleteTarget = ref(null);
const testResult = ref(null);
const step = ref(1);
const form = ref(defaultForm());

const activeDevices = computed(() => devices.value.filter(
    (device) => device.provisioning_status === "active" && device.enabled,
));

function defaultForm() {
    return {
        name: "",
        description: "",
        enabled: false,
        trigger_type: "sensor_change",
        condition_logic: "all",
        field: "temperature",
        operator: "greater_than",
        value: 28,
        device_key: "air_conditioner",
        action: "turn_on",
        cooldown_seconds: 300,
        start_time: "",
        end_time: "",
        days_of_week_json: [],
    };
}

function payload() {
    let conditionValue = form.value.value;
    if (form.value.field === "presence") {
        conditionValue = String(conditionValue) === "true";
    }
    const condition = form.value.field === "local_time"
        ? {
            source: "time",
            field: "local_time",
            operator: "between",
            value: { start: form.value.start_time, end: form.value.end_time },
        }
        : {
            source: "environment",
            field: form.value.field,
            operator: form.value.operator,
            value: conditionValue,
        };
    return {
        name: form.value.name,
        description: form.value.description,
        enabled: form.value.enabled,
        trigger_type: form.value.trigger_type,
        conditions_json: [condition],
        actions_json: [{
            type: "device_control",
            device_key: form.value.device_key,
            action: form.value.action,
        }],
        condition_logic: form.value.condition_logic,
        cooldown_seconds: Number(form.value.cooldown_seconds),
        priority: 100,
        timezone: "Asia/Taipei",
        days_of_week_json: form.value.days_of_week_json,
    };
}

async function loadPage() {
    loading.value = true;
    error.value = "";
    try {
        const [rulesResponse, devicesResponse, statusResponse] = await Promise.all([
            smartHomeService.automations(),
            smartHomeService.deviceRegistry({ status: "active" }),
            smartHomeService.automationEngineStatus(),
        ]);
        rules.value = rulesResponse.data;
        devices.value = devicesResponse.data;
        engine.value = statusResponse.data;
    } catch (requestError) {
        error.value = requestError.message;
    } finally {
        loading.value = false;
    }
}

function openCreate() {
    editId.value = null;
    form.value = defaultForm();
    step.value = 1;
    testResult.value = null;
    editorOpen.value = true;
}

function openEdit(rule) {
    const condition = rule.conditions_json[0];
    const action = rule.actions_json[0];
    editId.value = rule.id;
    form.value = {
        ...defaultForm(),
        name: rule.name,
        description: rule.description,
        enabled: Boolean(rule.enabled),
        trigger_type: rule.trigger_type,
        condition_logic: rule.condition_logic,
        field: condition.field,
        operator: condition.operator,
        value: condition.source === "time" ? "" : condition.value,
        start_time: condition.source === "time" ? condition.value.start : "",
        end_time: condition.source === "time" ? condition.value.end : "",
        device_key: action.device_key,
        action: action.action,
        cooldown_seconds: rule.cooldown_seconds,
        days_of_week_json: rule.days_of_week_json || [],
    };
    step.value = 1;
    testResult.value = null;
    editorOpen.value = true;
}

async function saveRule() {
    saving.value = true;
    error.value = "";
    try {
        if (editId.value) {
            await smartHomeService.replaceAutomation(editId.value, payload());
        } else {
            await smartHomeService.createAutomation(payload());
        }
        success.value = editId.value ? "Automation Rule 已更新。" : "Automation Rule 已建立。";
        editorOpen.value = false;
        await loadPage();
    } catch (requestError) {
        error.value = requestError.message;
    } finally {
        saving.value = false;
    }
}

async function toggleRule(rule) {
    try {
        if (rule.enabled) await smartHomeService.disableAutomation(rule.id);
        else await smartHomeService.enableAutomation(rule.id);
        success.value = `${rule.name} 已${rule.enabled ? "停用" : "啟用"}。`;
        await loadPage();
    } catch (requestError) {
        error.value = requestError.message;
    }
}

async function testRule(rule) {
    try {
        testResult.value = (await smartHomeService.testAutomation(rule.id)).data;
        success.value = `${rule.name} 測試完成，未控制硬體。`;
    } catch (requestError) {
        error.value = requestError.message;
    }
}

async function runRule(rule) {
    try {
        const result = (await smartHomeService.runAutomation(rule.id)).data;
        success.value = `${rule.name} 執行結果：${result.status}`;
        await loadPage();
    } catch (requestError) {
        error.value = requestError.message;
    }
}

async function confirmDelete() {
    try {
        await smartHomeService.deleteAutomation(deleteTarget.value.id);
        success.value = "Automation Rule 已刪除。";
        deleteTarget.value = null;
        await loadPage();
    } catch (requestError) {
        error.value = requestError.message;
        deleteTarget.value = null;
    }
}

function conditionSummary(rule) {
    const item = rule.conditions_json[0];
    if (item.source === "time") {
        return `${item.value.start}–${item.value.end}`;
    }
    return `${item.field} ${item.operator} ${item.value}`;
}

onMounted(loadPage);
</script>

<template>
    <section class="page-intro">
        <div>
            <p class="eyebrow">Energy Automation</p>
            <h2>Automation Engine</h2>
            <p>依 Sensor、時間與 Device State 執行規則；所有控制統一經由 DeviceControlService。</p>
        </div>
        <button class="button primary" @click="openCreate">建立 Automation</button>
    </section>
    <div v-if="success" class="notice success-notice">{{ success }}</div>
    <div class="notice info-notice">
        Engine：<StatusBadge :value="engine.status || 'unknown'" />
        Active Rules：{{ engine.active_rule_count || 0 }}
        · Last Evaluation：{{ formatTaipeiTime(engine.last_evaluation_at) }}
    </div>
    <PageState :loading="loading" :error="error" :empty="rules.length === 0" @retry="loadPage">
        <section class="automation-list">
            <article v-for="rule in rules" :key="rule.id" class="automation-card">
                <div class="automation-index">{{ String(rule.id).padStart(2, "0") }}</div>
                <div class="automation-content">
                    <div class="section-heading">
                        <div>
                            <h3>{{ rule.name }}</h3>
                            <StatusBadge :value="rule.enabled ? 'online' : 'offline'" />
                            <StatusBadge :value="rule.trigger_type" />
                        </div>
                        <label class="switch">
                            <input type="checkbox" :checked="rule.enabled" @change="toggleRule(rule)">
                            <span></span>
                        </label>
                    </div>
                    <p>{{ rule.description || "尚無說明" }}</p>
                    <div class="rule-flow">
                        <div><small>Trigger</small><strong>{{ rule.trigger_type }}</strong></div>
                        <span>→</span>
                        <div><small>Condition</small><strong>{{ conditionSummary(rule) }}</strong></div>
                        <span>→</span>
                        <div><small>Action</small><strong>{{ rule.actions_json[0].device_key }} · {{ rule.actions_json[0].action }}</strong></div>
                    </div>
                    <p class="last-result">
                        Last Triggered：{{ formatTaipeiTime(rule.last_triggered_at) }}
                        · Next Run：{{ formatTaipeiTime(rule.next_run_at) }}
                        · Cooldown：{{ rule.cooldown_seconds }} 秒
                    </p>
                    <div class="inline-actions">
                        <button class="button secondary" @click="openEdit(rule)">編輯</button>
                        <button class="button secondary" @click="testRule(rule)">測試</button>
                        <button class="button secondary" @click="runRule(rule)">立即執行</button>
                        <button class="button danger" @click="deleteTarget = rule">刪除</button>
                    </div>
                </div>
            </article>
        </section>
    </PageState>

    <div v-if="editorOpen" class="modal-backdrop">
        <section class="modal-card automation-editor" role="dialog" aria-modal="true">
            <div class="section-heading">
                <div><p class="eyebrow">Step {{ step }} / 5</p><h2>{{ editId ? "編輯" : "建立" }} Automation</h2></div>
                <button class="icon-button" @click="editorOpen = false">×</button>
            </div>
            <div v-if="step === 1" class="form-grid">
                <label>名稱<input v-model="form.name" required></label>
                <label>說明<textarea v-model="form.description"></textarea></label>
                <label>Trigger
                    <select v-model="form.trigger_type">
                        <option value="sensor_change">Sensor Change</option>
                        <option value="schedule">Schedule</option>
                        <option value="interval">Interval</option>
                        <option value="manual">Manual</option>
                    </select>
                </label>
            </div>
            <div v-if="step === 2" class="form-grid">
                <label>條件來源
                    <select v-model="form.field">
                        <option value="temperature">溫度</option>
                        <option value="humidity">濕度</option>
                        <option value="presence">有人／無人</option>
                        <option value="local_time">本地時間</option>
                    </select>
                </label>
                <template v-if="form.field === 'local_time'">
                    <label>開始<input v-model="form.start_time" type="time"></label>
                    <label>結束<input v-model="form.end_time" type="time"></label>
                </template>
                <template v-else>
                    <label>Operator
                        <select v-model="form.operator">
                            <option value="equals">equals</option>
                            <option value="greater_than">greater_than</option>
                            <option value="greater_than_or_equal">greater_than_or_equal</option>
                            <option value="less_than">less_than</option>
                            <option value="less_than_or_equal">less_than_or_equal</option>
                        </select>
                    </label>
                    <label>Value
                        <select v-if="form.field === 'presence'" v-model="form.value">
                            <option value="true">有人</option>
                            <option value="false">無人</option>
                        </select>
                        <input v-else v-model.number="form.value" type="number" step="0.1">
                    </label>
                </template>
            </div>
            <div v-if="step === 3" class="form-grid">
                <label>Cooldown 秒數<input v-model.number="form.cooldown_seconds" type="number" min="0"></label>
                <p class="form-hint">Hysteresis 請建立成對 Rule，例如高於 28°C 開啟、低於 26°C 關閉。</p>
            </div>
            <div v-if="step === 4" class="form-grid">
                <label>Active Device
                    <select v-model="form.device_key">
                        <option v-for="device in activeDevices" :key="device.device_key" :value="device.device_key">{{ device.name }}</option>
                    </select>
                </label>
                <label>Action
                    <select v-model="form.action">
                        <option value="turn_on">turn_on</option>
                        <option value="turn_off">turn_off</option>
                        <option value="enable">enable</option>
                        <option value="disable">disable</option>
                    </select>
                </label>
            </div>
            <div v-if="step === 5" class="review-panel">
                <h3>確認規則</h3>
                <p>{{ form.name }} · {{ form.trigger_type }}</p>
                <p>{{ form.field }} {{ form.operator }} {{ form.value }}</p>
                <p>{{ form.device_key }} → {{ form.action }}</p>
                <label><input v-model="form.enabled" type="checkbox"> 建立後立即啟用</label>
            </div>
            <div class="modal-actions">
                <button class="button secondary" :disabled="step === 1" @click="step--">上一步</button>
                <button v-if="step < 5" class="button primary" :disabled="step === 1 && !form.name" @click="step++">下一步</button>
                <button v-else class="button primary" :disabled="saving" @click="saveRule">{{ saving ? "儲存中…" : "儲存" }}</button>
            </div>
        </section>
    </div>
    <div v-if="testResult" class="notice info-notice">
        測試結果：Condition {{ testResult.condition.matched ? "符合" : "不符合" }}；
        Action {{ testResult.actions.every((item) => item.valid) ? "有效" : "無效" }}；未執行硬體控制。
    </div>
    <ConfirmDialog
        :open="Boolean(deleteTarget)"
        title="刪除 Automation"
        :message="deleteTarget ? `確定刪除「${deleteTarget.name}」？` : ''"
        @cancel="deleteTarget = null"
        @confirm="confirmDelete"
    />
</template>
