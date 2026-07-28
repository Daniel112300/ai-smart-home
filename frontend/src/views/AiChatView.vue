<script setup>
import { nextTick, onMounted, ref } from "vue";

import { smartHomeService } from "../services/smartHomeService";


const message = ref("");
const sending = ref(false);
const error = ref("");
const chatList = ref(null);
const decision = ref(null);
const context = ref(null);
const decisionHistory = ref([]);
const decisionLoading = ref(true);
const messages = ref([
    {
        role: "assistant",
        content: "你好，我是 AI Smart Home 的 Mock AI Agent。你可以詢問室溫、控制客廳燈或冷氣，或描述排程需求。",
    },
]);
const examples = ["幫我開啟客廳燈", "現在房間幾度？", "幫我關閉冷氣", "建立晚上十點關燈的排程"];

async function sendMessage(content = message.value) {
    const text = content.trim();
    if (!text || sending.value) return;
    messages.value.push({ role: "user", content: text });
    message.value = "";
    sending.value = true;
    error.value = "";
    await scrollToBottom();
    try {
        const response = await smartHomeService.sendAiMessage(text);
        messages.value.push({
            role: "assistant",
            content: response.data.reply,
            task: response.data.task,
        });
    } catch (requestError) {
        error.value = requestError.message;
        messages.value.push({
            role: "system",
            content: "AI Service 暫時無法使用。基本 Device 手動控制仍可從 Device 頁面操作。",
        });
    } finally {
        sending.value = false;
        await scrollToBottom();
    }
}

async function scrollToBottom() {
    await nextTick();
    chatList.value?.scrollTo({ top: chatList.value.scrollHeight, behavior: "smooth" });
}

async function loadDecisionWorkspace(refresh = false) {
    decisionLoading.value = true;
    try {
        const [decisionResponse, contextResponse, historyResponse] = await Promise.all([
            refresh
                ? smartHomeService.decisionRecommendation()
                : smartHomeService.decisionRecommendation(),
            smartHomeService.decisionContext(),
            smartHomeService.decisionHistory({ limit: 8 }),
        ]);
        decision.value = decisionResponse.data;
        context.value = contextResponse.data;
        decisionHistory.value = historyResponse.data;
    } catch (requestError) {
        error.value = requestError.message;
    } finally {
        decisionLoading.value = false;
    }
}

onMounted(loadDecisionWorkspace);
</script>

<template>
    <section class="page-intro">
        <div>
            <p class="eyebrow">AI Workspace · Mock Providers</p>
            <h2>Decision Engine</h2>
            <p>整合 Environment、Budget、Weather、Calendar、Presence、Comfort、Device 與 Automation Context。</p>
        </div>
        <button class="button secondary" :disabled="decisionLoading" @click="loadDecisionWorkspace(true)">
            {{ decisionLoading ? "分析中…" : "重新分析" }}
        </button>
    </section>
    <section v-if="decision" class="decision-workspace">
        <article class="panel decision-recommendation">
            <p class="eyebrow">Current Recommendation</p>
            <h2>{{ decision.recommendation }}</h2>
            <strong class="confidence">{{ Math.round(decision.confidence * 100) }}%</strong>
            <p>{{ decision.explanation }}</p>
            <div class="notice info-notice">
                {{ decision.execution.reason }}
            </div>
        </article>
        <article class="panel">
            <p class="eyebrow">Current Context</p>
            <div class="context-grid">
                <span>Indoor：{{ context?.environment?.indoor_temperature ?? "—" }} °C</span>
                <span>Humidity：{{ context?.environment?.indoor_humidity ?? "—" }} %</span>
                <span>Presence：{{ context?.presence?.state || "unknown" }}</span>
                <span>Weather：{{ context?.weather?.weather || "unknown" }}</span>
                <span>Comfort：{{ context?.comfort?.comfort_score ?? "—" }}</span>
                <span>Budget：{{ context?.budget?.remaining_kwh ?? "—" }} kWh</span>
                <span>Energy：{{ context?.energy?.predicted_daily_kwh ?? "—" }} kWh/day</span>
                <span>Automation：{{ context?.automation?.active_count || 0 }} active</span>
            </div>
        </article>
        <article class="panel decision-timeline">
            <p class="eyebrow">Decision Timeline</p>
            <div v-for="item in decisionHistory" :key="item.id" class="timeline-item">
                <strong>{{ item.recommendation }}</strong>
                <span>{{ Math.round(item.confidence * 100) }}% · {{ item.source }}</span>
            </div>
        </article>
    </section>
    <section class="chat-shell">
        <aside class="chat-info">
            <div class="ai-orb">AI</div>
            <p class="eyebrow">Mock AI Agent</p>
            <h2>自然語言控制</h2>
            <p>AI Chat 只透過 Flask Backend Service 建立 Task，不直接操作硬體 Adapter。</p>
            <div class="safety-note">
                <strong>安全邊界</strong>
                <span>所有 Device Action 都會經過 Capability 與 Service 驗證。</span>
            </div>
        </aside>
        <section class="chat-panel">
            <div ref="chatList" class="message-list" aria-live="polite">
                <article v-for="(item, index) in messages" :key="index" class="message" :class="item.role">
                    <span class="message-role">{{ item.role === "user" ? "You" : item.role === "assistant" ? "AI" : "!" }}</span>
                    <div>
                        <p>{{ item.content }}</p>
                        <small v-if="item.task">Task：{{ item.task.status }}</small>
                    </div>
                </article>
                <article v-if="sending" class="message assistant">
                    <span class="message-role">AI</span>
                    <div class="typing"><i></i><i></i><i></i></div>
                </article>
            </div>
            <div class="chat-examples">
                <button v-for="example in examples" :key="example" @click="sendMessage(example)">{{ example }}</button>
            </div>
            <form class="chat-form" @submit.prevent="sendMessage()">
                <label class="sr-only" for="chat-message">輸入訊息</label>
                <input id="chat-message" v-model="message" placeholder="輸入自然語言指令…" autocomplete="off">
                <button class="button primary" :disabled="sending || !message.trim()">傳送</button>
            </form>
            <p v-if="error" class="inline-error">{{ error }}</p>
        </section>
    </section>
</template>
