<script setup>
import { nextTick, onMounted, ref } from "vue";

import { smartHomeService } from "../services/smartHomeService";

const sessions = ref([]);
const sessionId = ref(null);
const messages = ref([]);
const pendingActions = ref([]);
const contextSummary = ref(null);
const provider = ref("mock");
const message = ref("");
const sending = ref(false);
const actionLoading = ref("");
const error = ref("");
const chatList = ref(null);

async function refreshSessions() {
    const response = await smartHomeService.aiSessions();
    sessions.value = response.data;
}

async function newSession() {
    const response = await smartHomeService.createAiSession();
    sessionId.value = response.data.session_id;
    messages.value = [];
    pendingActions.value = [];
    await refreshSessions();
}

async function selectSession(id) {
    sessionId.value = id;
    const [messageResponse, actionResponse] = await Promise.all([
        smartHomeService.aiMessages(id),
        smartHomeService.pendingAiActions(id),
    ]);
    messages.value = messageResponse.data;
    pendingActions.value = actionResponse.data;
    await scrollBottom();
}

async function sendMessage() {
    const text = message.value.trim();
    if (!text || sending.value) return;
    messages.value.push({ role: "user", content: text });
    message.value = "";
    sending.value = true;
    error.value = "";
    try {
        const response = await smartHomeService.sendAiMessage(text, sessionId.value);
        sessionId.value = response.data.session_id;
        provider.value = response.data.provider;
        contextSummary.value = response.data.decision_context_summary;
        pendingActions.value.push(...response.data.pending_actions);
        messages.value.push({
            role: "assistant",
            content: response.data.assistant_message,
        });
        await refreshSessions();
    } catch (requestError) {
        error.value = requestError.message;
    } finally {
        sending.value = false;
        await scrollBottom();
    }
}

async function decide(action, decision) {
    actionLoading.value = action.action_id;
    error.value = "";
    try {
        const response = decision === "confirm"
            ? await smartHomeService.confirmAiAction(action.action_id)
            : await smartHomeService.rejectAiAction(action.action_id);
        action.status = response.data.action?.status || response.data.status;
        if (response.data.assistant_message) {
            messages.value.push({
                role: "assistant",
                content: response.data.assistant_message,
            });
        }
    } catch (requestError) {
        error.value = requestError.message;
    } finally {
        actionLoading.value = "";
    }
}

async function scrollBottom() {
    await nextTick();
    chatList.value?.scrollTo({ top: chatList.value.scrollHeight });
}

onMounted(async () => {
    try {
        await refreshSessions();
        if (sessions.value.length) await selectSession(sessions.value[0].session_id);
        else await newSession();
    } catch (requestError) {
        error.value = requestError.message;
    }
});
</script>

<template>
    <section class="page-intro">
        <div>
            <p class="eyebrow">AI Workspace</p>
            <h2>AI Smart Home 對話</h2>
            <p>依目前 Decision Context 提供建議；任何設備控制與 Automation 建立都需要確認。</p>
        </div>
        <span class="status-badge">{{ provider }}</span>
    </section>

    <section class="chat-shell">
        <aside class="chat-info">
            <button class="button primary" @click="newSession">新增對話</button>
            <button
                v-for="session in sessions"
                :key="session.session_id"
                class="button secondary"
                @click="selectSession(session.session_id)"
            >
                {{ session.title }}
            </button>
            <div v-if="contextSummary" class="safety-note">
                <strong>Decision Context 摘要</strong>
                <span>建立時間：{{ contextSummary.built_at || "資料不足" }}</span>
                <span>Presence：{{ contextSummary.presence?.state || "unknown" }}</span>
                <span>Comfort：{{ contextSummary.comfort?.comfort_score ?? "unknown" }}</span>
            </div>
        </aside>

        <section class="chat-panel">
            <div ref="chatList" class="message-list" aria-live="polite">
                <article
                    v-for="item in messages"
                    :key="item.id || `${item.role}-${item.content}`"
                    class="message"
                    :class="item.role"
                >
                    <span class="message-role">{{ item.role === "user" ? "You" : "AI" }}</span>
                    <p>{{ item.content }}</p>
                </article>
                <article v-if="sending" class="message assistant">
                    <span class="message-role">AI</span>
                    <div class="typing"><i></i><i></i><i></i></div>
                </article>
            </div>

            <article v-for="action in pendingActions" :key="action.action_id" class="panel">
                <p class="eyebrow">需要確認</p>
                <strong>{{ action.tool_name }}</strong>
                <pre>{{ JSON.stringify(action.arguments, null, 2) }}</pre>
                <p>狀態：{{ action.status }}</p>
                <div v-if="action.status === 'pending'">
                    <button
                        class="button primary"
                        :disabled="actionLoading === action.action_id"
                        @click="decide(action, 'confirm')"
                    >確認</button>
                    <button
                        class="button secondary"
                        :disabled="actionLoading === action.action_id"
                        @click="decide(action, 'reject')"
                    >拒絕</button>
                </div>
            </article>

            <form class="chat-form" @submit.prevent="sendMessage">
                <label class="sr-only" for="chat-message">輸入訊息</label>
                <input
                    id="chat-message"
                    v-model="message"
                    autocomplete="off"
                    placeholder="詢問目前環境或提出設備控制要求"
                >
                <button class="button primary" :disabled="sending || !message.trim()">送出</button>
            </form>
            <p v-if="error" class="inline-error">{{ error }}</p>
        </section>
    </section>
</template>
