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
let searchTimer;

async function loadHistory() {
    loading.value = true;
    error.value = "";
    try {
        result.value = (await smartHomeService.history(filters.value)).data;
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
                <option value="ai_interaction">AI Interaction</option>
                <option value="error">Error Log</option>
            </select>
        </label>
        <label>日期<input v-model="filters.date" type="date"></label>
        <label class="filter-grow">關鍵字<input v-model="filters.keyword" type="search" placeholder="搜尋紀錄"></label>
    </section>
    <PageState :loading="loading" :error="error" :empty="result.items.length === 0" @retry="loadHistory">
        <section class="panel table-panel">
            <div class="table-scroll">
                <table>
                    <thead>
                        <tr>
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
                        </tr>
                    </thead>
                    <tbody>
                        <tr v-for="entry in result.items" :key="`${entry.created_at}-${entry.message}`">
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
                        </tr>
                    </tbody>
                </table>
            </div>
            <div class="pagination">
                <span>共 {{ result.total_items }} 筆</span>
                <div>
                    <button class="button secondary" :disabled="filters.page <= 1" @click="filters.page--; loadHistory()">上一頁</button>
                    <span>第 {{ filters.page }} 頁</span>
                    <button class="button secondary" :disabled="filters.page * filters.page_size >= result.total_items" @click="filters.page++; loadHistory()">下一頁</button>
                </div>
            </div>
        </section>
    </PageState>
</template>
