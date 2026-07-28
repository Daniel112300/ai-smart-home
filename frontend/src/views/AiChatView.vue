<script setup>
import { computed, nextTick, onMounted, ref } from "vue";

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

const uniqueEvents = computed(() => {
    const seen = new Set();
    return autonomousEvents.value.filter((event) => {
        if (seen.has(event.event_type)) return false;
        seen.add(event.event_type);
        return true;
    });
});

const visibleMessages = computed(() => messages.value.filter(
    (item) => ["user", "assistant"].includes(item.role),
));

const deviceNames = {
    air_conditioner: "客廳冷氣",
    fan: "風扇",
    living_room_light: "客廳燈",
    bedroom_light: "臥室燈",
};

function actionDeviceName(action) {
    const deviceId = action.arguments?.device_id;
    return deviceNames[deviceId] || deviceId || "設備";
}

function actionVerb(action) {
    return action.arguments?.action === "turn_off" ? "關閉" : "開啟";
}

function actionStatus(action) {
    return {
        pending: "等待確認",
        succeeded: "執行成功",
        rejected: "已取消",
        failed: "執行失敗",
        expired: "已逾時",
    }[action.status] || action.status;
}

function microphoneText(status) {
    return {
        idle: "準備就緒",
        recording: "錄音中",
        processing: "辨識中",
        error: "語音輸入失敗",
        unavailable: "無法使用麥克風",
    }[status] || status;
}

function eventName(type) {
    return {
        temperature_threshold_crossed: "室內溫度偏高",
        humidity_threshold_crossed: "室內濕度偏高",
        home_became_empty: "偵測到家中無人",
        weather_heat_warning: "今日高溫警示",
        budget_risk_changed: "用電預算提醒",
        sensor_became_stale: "環境資料需要更新",
    }[type] || "智慧家庭提醒";
}

function eventDescription(type) {
    return {
        temperature_threshold_crossed: "室內溫度較高，建議適時開啟冷氣。",
        humidity_threshold_crossed: "室內濕度較高，建議加強通風。",
        home_became_empty: "家中目前無人，可關閉不需要的設備。",
        weather_heat_warning: "今日氣溫偏高，請留意室內溫度。",
        budget_risk_changed: "本月用電接近預算，建議節約用電。",
        sensor_became_stale: "環境資料較久未更新，請稍後再查看。",
    }[type] || "AI 已根據家庭狀態提供一項建議。";
}

function displayMessage(content) {
    return String(content || "")
        .replace(
            "設備操作已完成，Device 狀態與 History 已同步更新。",
            "設備操作已完成，設備狀態與活動紀錄已同步更新。",
        )
        .replace("待執行 Action", "待確認操作")
        .replace("Device 狀態與 History", "設備狀態與活動紀錄");
}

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
            <p class="eyebrow">AI 居家助理</p>
            <h2>智慧家庭對話</h2>
            <p>詢問家中狀況或提出控制需求；執行設備操作前會先請你確認。</p>
        </div>
    </section>

    <section class="chat-shell">
        <aside class="chat-info">
            <button class="button primary" @click="newSession">＋ 新對話</button>
            <div v-if="contextSummary" class="safety-note">
                <strong>目前家庭狀態</strong>
                <span>{{ contextSummary.presence?.state === "home" ? "有人在家" : "目前無人在家" }}</span>
                <span>室內溫度：{{ contextSummary.environment?.indoor_temperature ?? "—" }}°C</span>
                <span>室內濕度：{{ contextSummary.environment?.indoor_humidity ?? "—" }}%</span>
                <span>舒適度：{{ contextSummary.comfort?.comfort_score ?? "—" }} / 100</span>
            </div>
        </aside>

        <section class="chat-panel">
            <div ref="chatList" class="message-list" aria-live="polite">
                <article
                    v-for="item in visibleMessages"
                    :key="item.id || `${item.role}-${item.content}`"
                    class="message"
                    :class="item.role"
                >
                    <span class="message-role">{{ item.role === "user" ? "你" : "AI 助理" }}</span>
                    <p>{{ displayMessage(item.content) }}</p>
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
                <p class="eyebrow">{{ action.status === "pending" ? "需要你的確認" : "AI 執行結果" }}</p>
                <strong>
                    {{ action.status === "succeeded" ? "✓ 已成功" : "AI 建議" }}{{ actionVerb(action) }}{{ actionDeviceName(action) }}
                </strong>
                <p>設備：{{ actionDeviceName(action) }}</p>
                <p>狀態：{{ actionStatus(action) }}</p>
                <p v-if="action.status === 'pending'">系統正在等待你的確認。</p>
                <div v-if="action.status === 'pending'">
                    <button
                        class="button primary"
                        :disabled="actionLoading === action.action_id"
                        @click="decide(action, 'confirm')"
                    >確認執行</button>
                    <button
                        class="button secondary"
                        :disabled="actionLoading === action.action_id"
                        @click="decide(action, 'reject')"
                    >取消</button>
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
            <p class="eyebrow">語音助理</p>
            <h2>按鍵說話</h2>
            <p>麥克風：{{ microphoneText(microphoneStatus) }}</p>
            <p>最近辨識：{{ lastTranscript || "尚無語音輸入" }}</p>
            <button class="button primary" @click="toggleRecording">
                {{ recording ? "停止錄音" : "開始錄音" }}
            </button>
        </article>

        <article class="panel">
            <p class="eyebrow">AI 自動建議</p>
            <h2>安全設定</h2>
            <label><input v-model="autonomousSettings.enabled" type="checkbox"> 啟用</label>
            <label>運行模式
                <select v-model="autonomousSettings.mode">
                    <option value="suggest_only">只提供建議</option>
                    <option value="safe_auto">安全自動控制</option>
                    <option value="full_auto">完整自動控制</option>
                </select>
            </label>
            <label>最低建議信心度
                <input v-model.number="autonomousSettings.minimum_confidence" type="number" min="0" max="1" step="0.05">
            </label>
            <label>操作間隔（分鐘）
                <input v-model.number="autonomousSettings.cooldown_minutes" type="number" min="0">
            </label>
            <label>每日操作上限
                <input v-model.number="autonomousSettings.daily_maximum_actions" type="number" min="0">
            </label>
            <p>今日已執行：{{ autonomous?.daily_action_count || 0 }} 次</p>
            <button class="button primary" @click="saveAutonomousSettings">儲存設定</button>
            <button class="button secondary" @click="evaluateAutonomous">立即評估</button>
        </article>

        <article class="panel">
            <p class="eyebrow">AI 建議紀錄</p>
            <div v-for="event in uniqueEvents.slice(0, 10)" :key="event.event_type">
                <strong>{{ eventName(event.event_type) }}</strong>
                <p>{{ eventDescription(event.event_type) }}</p>
                <small>{{ event.status === "executed" ? "已執行" : "已提供建議" }}</small>
            </div>
        </article>
    </section>
</template>
