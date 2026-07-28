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
const recording = ref(false);
const microphoneStatus = ref("idle");
const lastTranscript = ref("");
const providers = ref({});
const autonomous = ref(null);
const autonomousSettings = ref({
    enabled: false, mode: "suggest_only", minimum_confidence: 0.85,
    cooldown_minutes: 30, daily_maximum_actions: 10,
});
const autonomousEvents = ref([]);
let mediaRecorder;
let audioChunks = [];

async function submitVoice(audio) {
    microphoneStatus.value = "processing";
    const form = new FormData();
    form.append("audio", audio, "voice.webm");
    if (sessionId.value) form.append("session_id", sessionId.value);
    const response = await smartHomeService.voiceAgent(form);
    lastTranscript.value = response.data.transcript;
    messages.value.push(
        { role: "user", content: response.data.transcript },
        { role: "assistant", content: response.data.assistant_message },
    );
    pendingActions.value.push(...response.data.pending_actions);
    sessionId.value = response.data.session_id;
    microphoneStatus.value = "idle";
    await scrollBottom();
}

async function runMockVoice() {
    recording.value = true;
    microphoneStatus.value = "recording";
    try {
        await submitVoice(new Blob(["mock-audio"], { type: "audio/webm" }));
    } finally {
        recording.value = false;
    }
}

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

async function toggleRecording() {
    if (recording.value) {
        mediaRecorder?.stop();
        return;
    }
    if (providers.value.speech?.status === "Mock") {
        try {
            await runMockVoice();
        } catch (requestError) {
            error.value = requestError.message;
            microphoneStatus.value = "error";
        }
        return;
    }
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        audioChunks = [];
        mediaRecorder = new MediaRecorder(stream);
        mediaRecorder.ondataavailable = (event) => audioChunks.push(event.data);
        mediaRecorder.onstop = async () => {
            recording.value = false;
            stream.getTracks().forEach((track) => track.stop());
            const audio = new Blob(audioChunks, { type: "audio/webm" });
            try {
                await submitVoice(audio);
            } catch (requestError) {
                error.value = requestError.message;
                microphoneStatus.value = "error";
            }
        };
        mediaRecorder.start();
        recording.value = true;
        microphoneStatus.value = "recording";
    } catch (requestError) {
        error.value = requestError.message;
        microphoneStatus.value = "unavailable";
    }
}

async function loadOperations() {
    const [providerResponse, statusResponse, settingsResponse, eventsResponse] =
        await Promise.all([
            smartHomeService.providerStatus(),
            smartHomeService.autonomousStatus(),
            smartHomeService.autonomousSettings(),
            smartHomeService.autonomousEvents(),
        ]);
    providers.value = providerResponse.data;
    autonomous.value = statusResponse.data;
    Object.assign(autonomousSettings.value, settingsResponse.data);
    autonomousEvents.value = eventsResponse.data;
}

async function saveAutonomousSettings() {
    const response = await smartHomeService.updateAutonomousSettings(
        autonomousSettings.value,
    );
    Object.assign(autonomousSettings.value, response.data);
}

async function evaluateAutonomous() {
    await smartHomeService.evaluateAutonomous();
    await loadOperations();
}

onMounted(async () => {
    try {
        await refreshSessions();
        if (sessions.value.length) await selectSession(sessions.value[0].session_id);
        else await newSession();
        await loadOperations();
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

            <article
                v-for="action in pendingActions"
                :key="action.action_id"
                class="panel pending-action-card"
            >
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

    <section class="settings-grid">
        <article class="panel">
            <p class="eyebrow">Voice Assistant</p>
            <h2>Push-to-Talk</h2>
            <p>Microphone：{{ microphoneStatus }}</p>
            <p>Speech Provider：{{ providers.speech?.status || "unknown" }}</p>
            <p>Wake Word：{{ providers.wake_word?.mode || "push_to_talk" }}</p>
            <p>Last Transcript：{{ lastTranscript || "尚無語音輸入" }}</p>
            <button class="button primary" @click="toggleRecording">
                {{ recording ? "停止錄音" : "開始錄音" }}
            </button>
        </article>

        <article class="panel">
            <p class="eyebrow">Autonomous AI</p>
            <h2>Safety Policy</h2>
            <label><input v-model="autonomousSettings.enabled" type="checkbox"> Enabled</label>
            <label>Mode
                <select v-model="autonomousSettings.mode">
                    <option value="suggest_only">suggest_only</option>
                    <option value="safe_auto">safe_auto</option>
                    <option value="full_auto">full_auto</option>
                </select>
            </label>
            <label>Minimum Confidence
                <input v-model.number="autonomousSettings.minimum_confidence" type="number" min="0" max="1" step="0.05">
            </label>
            <label>Cooldown Minutes
                <input v-model.number="autonomousSettings.cooldown_minutes" type="number" min="0">
            </label>
            <label>Daily Maximum Actions
                <input v-model.number="autonomousSettings.daily_maximum_actions" type="number" min="0">
            </label>
            <p>Last Event：{{ autonomous?.last_event?.event_type || "none" }}</p>
            <p>Daily Action Count：{{ autonomous?.daily_action_count || 0 }}</p>
            <p>Blocked Reason：{{ autonomous?.blocked_reason || "none" }}</p>
            <button class="button primary" @click="saveAutonomousSettings">儲存設定</button>
            <button class="button secondary" @click="evaluateAutonomous">立即評估</button>
        </article>

        <article class="panel">
            <p class="eyebrow">Provider Status</p>
            <h2>Runtime</h2>
            <p v-for="(item, key) in providers" :key="key">
                {{ key }}：{{ item.status }}
            </p>
        </article>

        <article class="panel">
            <p class="eyebrow">Decision Timeline</p>
            <div v-for="event in autonomousEvents.slice(0, 10)" :key="event.event_key">
                <strong>{{ event.event_type }}</strong>
                <p>{{ event.reasoning_summary }}</p>
                <small>{{ event.status }} · {{ event.blocked_reason || "allowed" }}</small>
            </div>
        </article>
    </section>
</template>
