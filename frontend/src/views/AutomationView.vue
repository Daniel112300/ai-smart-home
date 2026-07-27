<script setup>
import { onMounted, ref } from "vue";

import PageState from "../components/PageState.vue";
import StatusBadge from "../components/StatusBadge.vue";
import { smartHomeService } from "../services/smartHomeService";


const rules = ref([]);
const loading = ref(true);
const error = ref("");
const success = ref("");

async function loadRules() {
    loading.value = true;
    error.value = "";
    try {
        rules.value = (await smartHomeService.automations()).data;
    } catch (requestError) {
        error.value = requestError.message;
    } finally {
        loading.value = false;
    }
}

async function toggleRule(rule) {
    try {
        await smartHomeService.updateAutomation(rule.automation_id, !rule.enabled);
        success.value = `${rule.name} 已${rule.enabled ? "停用" : "啟用"}。`;
        await loadRules();
    } catch (requestError) {
        error.value = requestError.message;
    }
}

onMounted(loadRules);
</script>

<template>
    <section class="page-intro">
        <div>
            <p class="eyebrow">Energy Automation</p>
            <h2>節能 Automation</h2>
            <p>Scheduler 位於 Raspberry Pi 5；MVP 顯示與切換 Mock 規則。</p>
        </div>
        <button class="button primary" disabled title="MVP 尚未開放建立">＋ 建立規則</button>
    </section>
    <div v-if="success" class="notice success-notice">{{ success }}</div>
    <PageState :loading="loading" :error="error" :empty="rules.length === 0" @retry="loadRules">
        <section class="automation-list">
            <article v-for="rule in rules" :key="rule.automation_id" class="automation-card">
                <div class="automation-index">{{ String(rule.automation_id).padStart(2, "0") }}</div>
                <div class="automation-content">
                    <div class="section-heading">
                        <div>
                            <h3>{{ rule.name }}</h3>
                            <StatusBadge :value="rule.enabled ? 'online' : 'offline'" />
                        </div>
                        <label class="switch">
                            <input type="checkbox" :checked="rule.enabled" @change="toggleRule(rule)">
                            <span></span>
                        </label>
                    </div>
                    <div class="rule-flow">
                        <div><small>Trigger</small><strong>{{ rule.trigger }}</strong></div>
                        <span>＋</span>
                        <div><small>Condition</small><strong>{{ rule.condition }}</strong></div>
                        <span>→</span>
                        <div><small>Action</small><strong>{{ rule.action }}</strong></div>
                    </div>
                    <p class="last-result">最近結果：{{ rule.last_result }}</p>
                </div>
            </article>
        </section>
    </PageState>
</template>
