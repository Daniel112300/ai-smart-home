<script setup>
import { onMounted, ref, watch } from "vue";

import PageState from "../components/PageState.vue";
import StatusBadge from "../components/StatusBadge.vue";
import { smartHomeService } from "../services/smartHomeService";
import { formatTaipeiTime } from "../utils/dateTime";


const result = ref({ items: [], page: 1, total_items: 0, page_size: 10 });
const loading = ref(true);
const error = ref("");
const filters = ref({ type: "all", keyword: "", date: "", page: 1, page_size: 5 });
const sensorFilters = ref({
    sensor_key: "room_temperature",
    capability: "",
    quality: "",
    source: "",
    controller_id: "",
    start: "",
    end: "",
});
const automationFilters = ref({
    rule_id: "",
    status: "",
    trigger_type: "",
    device_id: "",
    error_code: "",
    start: "",
    end: "",
});
let searchTimer;

function sensorQueryParams() {
    return {
        capability: sensorFilters.value.capability || undefined,
        quality: sensorFilters.value.quality || undefined,
        source: sensorFilters.value.source || undefined,
        controller_id: sensorFilters.value.controller_id || undefined,
        start: sensorFilters.value.start
            ? new Date(sensorFilters.value.start).toISOString()
            : undefined,
        end: sensorFilters.value.end
            ? new Date(sensorFilters.value.end).toISOString()
            : undefined,
    };
}

async function loadHistory() {
    loading.value = true;
    error.value = "";
    try {
        if (filters.value.type === "sensor") {
            const sensorItems = (
                await smartHomeService.sensorHistory(
                    sensorFilters.value.sensor_key,
                    sensorQueryParams(),
                )
            ).data;
            result.value = {
                items: sensorItems,
                page: 1,
                page_size: sensorItems.length,
                total_items: sensorItems.length,
            };
        } else if (filters.value.type === "automation_execution") {
            const items = (await smartHomeService.automationExecutions({
                ...automationFilters.value,
                rule_id: automationFilters.value.rule_id || undefined,
                start: automationFilters.value.start
                    ? new Date(automationFilters.value.start).toISOString()
                    : undefined,
                end: automationFilters.value.end
                    ? new Date(automationFilters.value.end).toISOString()
                    : undefined,
            })).data;
            result.value = {
                items,
                page: 1,
                page_size: items.length,
                total_items: items.length,
            };
        } else {
            result.value = (await smartHomeService.history(filters.value)).data;
        }
    } catch (requestError) {
        error.value = requestError.message;
    } finally {
        loading.value = false;
    }
}

watch(() => [filters.value.type, filters.value.keyword, filters.value.date], () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
        filters.value.page = 1;
        loadHistory();
    }, 250);
});

watch(sensorFilters, () => {
    if (filters.value.type !== "sensor") return;
    clearTimeout(searchTimer);
    searchTimer = setTimeout(loadHistory, 250);
}, { deep: true });

watch(automationFilters, () => {
    if (filters.value.type !== "automation_execution") return;
    clearTimeout(searchTimer);
    searchTimer = setTimeout(loadHistory, 250);
}, { deep: true });

onMounted(loadHistory);
</script>

<template>
    <section class="page-intro">
        <div>
            <p class="eyebrow">Traceability</p>
            <h2>History</h2>
            <p>集中查閱 Device、Sensor、Automation、AI 與 Error Log。</p>
        </div>
    </section>
    <section class="filter-bar">
        <label>類型
            <select v-model="filters.type">
                <option value="all">全部</option>
                <option value="device_control">Device Control</option>
                <option value="sensor">Sensor</option>
                <option value="automation">Automation</option>
                <option value="automation_execution">Automation Execution</option>
                <option value="ai_interaction">AI Interaction</option>
                <option value="error">Error Log</option>
            </select>
        </label>
        <label>日期<input v-model="filters.date" type="date"></label>
        <label class="filter-grow">關鍵字<input v-model="filters.keyword" type="search" placeholder="搜尋紀錄"></label>
    </section>
    <section v-if="filters.type === 'automation_execution'" class="filter-bar sensor-filter-bar">
        <label>Rule ID<input v-model="automationFilters.rule_id" type="number" min="1"></label>
        <label>Status
            <select v-model="automationFilters.status">
                <option value="">全部</option>
                <option value="success">success</option>
                <option value="partial_success">partial_success</option>
                <option value="failed">failed</option>
                <option value="skipped">skipped</option>
            </select>
        </label>
        <label>Trigger
            <select v-model="automationFilters.trigger_type">
                <option value="">全部</option>
                <option value="sensor_change">sensor_change</option>
                <option value="schedule">schedule</option>
                <option value="interval">interval</option>
                <option value="manual">manual</option>
            </select>
        </label>
        <label>Device<input v-model="automationFilters.device_id" placeholder="air_conditioner"></label>
        <label>Error Code<input v-model="automationFilters.error_code"></label>
        <label>開始<input v-model="automationFilters.start" type="datetime-local"></label>
        <label>結束<input v-model="automationFilters.end" type="datetime-local"></label>
    </section>
    <section v-if="filters.type === 'sensor'" class="filter-bar sensor-filter-bar">
        <label>Sensor
            <select v-model="sensorFilters.sensor_key">
                <option value="room_temperature">室內溫度</option>
                <option value="room_humidity">室內濕度</option>
                <option value="room_presence">人體存在</option>
            </select>
        </label>
        <label>Capability<input v-model="sensorFilters.capability" placeholder="temperature_sensor"></label>
        <label>Quality
            <select v-model="sensorFilters.quality">
                <option value="">全部</option>
                <option value="good">good</option>
                <option value="degraded">degraded</option>
                <option value="invalid">invalid</option>
                <option value="unknown">unknown</option>
            </select>
        </label>
        <label>Source<input v-model="sensorFilters.source" placeholder="mock / esp32_push"></label>
        <label>Controller<input v-model="sensorFilters.controller_id" placeholder="smart_box_01"></label>
        <label>開始<input v-model="sensorFilters.start" type="datetime-local"></label>
        <label>結束<input v-model="sensorFilters.end" type="datetime-local"></label>
    </section>
    <PageState :loading="loading" :error="error" :empty="result.items.length === 0" @retry="loadHistory">
        <section class="panel table-panel">
            <div class="table-scroll">
                <table>
                    <thead>
                        <tr>
                            <template v-if="filters.type === 'sensor'">
                                <th>Sensor</th>
                                <th>Value</th>
                                <th>Unit</th>
                                <th>Quality</th>
                                <th>Source</th>
                                <th>Measured At</th>
                                <th>Received At</th>
                                <th>Controller</th>
                            </template>
                            <template v-else-if="filters.type === 'automation_execution'">
                                <th>Rule</th>
                                <th>Condition</th>
                                <th>Trigger</th>
                                <th>Source</th>
                                <th>Started</th>
                                <th>Completed</th>
                                <th>Status</th>
                                <th>Error</th>
                            </template>
                            <template v-else>
                            <th>Type</th>
                            <th>內容</th>
                            <th>Device ID</th>
                            <th>Action</th>
                            <th>State</th>
                            <th>Source</th>
                            <th>Adapter</th>
                            <th>Simulated</th>
                            <th>Controller</th>
                            <th>Result</th>
                            <th>Error Code</th>
                            <th>時間</th>
                            </template>
                        </tr>
                    </thead>
                    <tbody>
                        <tr v-for="entry in result.items" :key="entry.id || `${entry.created_at}-${entry.message}`">
                            <template v-if="filters.type === 'sensor'">
                                <td><code>{{ entry.sensor_key }}</code></td>
                                <td>{{ entry.value_numeric ?? entry.value_boolean ?? entry.value_text ?? "—" }}</td>
                                <td>{{ entry.unit }}</td>
                                <td><StatusBadge :value="entry.quality" /></td>
                                <td>{{ entry.source }}</td>
                                <td>{{ formatTaipeiTime(entry.measured_at) }}</td>
                                <td>{{ formatTaipeiTime(entry.received_at) }}</td>
                                <td><code>{{ entry.controller_id }}</code></td>
                            </template>
                            <template v-else-if="filters.type === 'automation_execution'">
                                <td>{{ entry.rule_name || entry.rule_id }}</td>
                                <td>{{ entry.condition_result?.matched ?? entry.condition_result ?? "—" }}</td>
                                <td><code>{{ entry.trigger_type }}</code></td>
                                <td><code>{{ entry.trigger_source }}</code></td>
                                <td>{{ formatTaipeiTime(entry.started_at) }}</td>
                                <td>{{ formatTaipeiTime(entry.completed_at) }}</td>
                                <td><StatusBadge :value="entry.status" /></td>
                                <td><code>{{ entry.error_code || "—" }}</code></td>
                            </template>
                            <template v-else>
                            <td><span class="type-label">{{ entry.history_type }}</span></td>
                            <td>{{ entry.message }}</td>
                            <td><code>{{ entry.device_id || "—" }}</code></td>
                            <td><code>{{ entry.action || "—" }}</code></td>
                            <td>{{ entry.previous_state || "—" }} → {{ entry.new_state || "—" }}</td>
                            <td><code>{{ entry.source || "—" }}</code></td>
                            <td>{{ entry.adapter_type === "esp32_http" ? "ESP32 HTTP" : entry.adapter_type || "—" }}</td>
                            <td>{{ entry.simulated === true || entry.simulated === 1 ? "Yes" : entry.simulated === false || entry.simulated === 0 ? "No" : "—" }}</td>
                            <td><StatusBadge :value="entry.controller_status || 'unknown'" /></td>
                            <td><StatusBadge :value="entry.result || entry.status" /></td>
                            <td><code>{{ entry.error_code || "—" }}</code></td>
                            <td>{{ formatTaipeiTime(entry.created_at) }}</td>
                            </template>
                        </tr>
                    </tbody>
                </table>
            </div>
            <div v-if="filters.type !== 'sensor'" class="pagination">
                <span>共 {{ result.total_items }} 筆</span>
                <div>
                    <button class="button secondary" :disabled="filters.page <= 1" @click="filters.page--; loadHistory()">上一頁</button>
                    <span>第 {{ filters.page }} 頁</span>
                    <button class="button secondary" :disabled="filters.page * filters.page_size >= result.total_items" @click="filters.page++; loadHistory()">下一頁</button>
                </div>
            </div>
            <div v-else class="pagination"><span>共 {{ result.total_items }} 筆 Sensor Reading</span></div>
        </section>
    </PageState>
</template>
