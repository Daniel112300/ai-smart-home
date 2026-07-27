<script setup>
import { nextTick, ref } from "vue";

import { smartHomeService } from "../services/smartHomeService";


const message = ref("");
const sending = ref(false);
const error = ref("");
const chatList = ref(null);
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
</script>

<template>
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
