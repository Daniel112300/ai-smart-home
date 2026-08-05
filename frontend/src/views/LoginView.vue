<script setup>
import { computed, nextTick, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";

import { isPasswordConfigured, login, setupPassword } from "../utils/auth";

const router = useRouter();
const route = useRoute();

const mode = ref("checking");
const password = ref("");
const confirmPassword = ref("");
const rememberMe = ref(false);
const error = ref("");
const submitting = ref(false);
const passwordInput = ref(null);

const isSetup = computed(() => mode.value === "setup");
const heading = computed(() => (isSetup.value ? "設定密碼" : "歡迎回來"));
const hint = computed(() => (
    isSetup.value
        ? "首次使用，請設定一組登入密碼。"
        : "請輸入密碼以進入系統。"
));
const submitLabel = computed(() => {
    if (submitting.value) {
        return isSetup.value ? "設定中…" : "登入中…";
    }
    return isSetup.value ? "設定並進入" : "登入";
});
const canSubmit = computed(() => {
    if (submitting.value || !password.value) {
        return false;
    }
    return isSetup.value ? Boolean(confirmPassword.value) : true;
});

onMounted(async () => {
    try {
        mode.value = (await isPasswordConfigured()) ? "login" : "setup";
    } catch {
        mode.value = "login";
    }
    nextTick(() => passwordInput.value?.focus());
});

function redirectAfterAuth() {
    const redirect = typeof route.query.redirect === "string" ? route.query.redirect : "/";
    router.replace(redirect);
}

async function handleLogin() {
    error.value = "";
    submitting.value = true;
    if (await login(password.value, rememberMe.value)) {
        redirectAfterAuth();
        return;
    }
    submitting.value = false;
    password.value = "";
    error.value = "密碼錯誤，請重新輸入。";
    nextTick(() => passwordInput.value?.focus());
}

async function handleSetup() {
    error.value = "";
    if (password.value.length < 4) {
        error.value = "密碼至少需要 4 個字元。";
        return;
    }
    if (password.value !== confirmPassword.value) {
        error.value = "兩次輸入的密碼不一致。";
        return;
    }
    submitting.value = true;
    try {
        await setupPassword(password.value);
        redirectAfterAuth();
    } catch (requestError) {
        submitting.value = false;
        error.value = requestError.message || "密碼設定失敗，請重試。";
    }
}

function handleSubmit() {
    if (isSetup.value) {
        return handleSetup();
    }
    return handleLogin();
}

function handleForgotPassword() {
    window.alert("喔喔！完蛋，還沒有忘記密碼功能");
}
</script>

<template>
    <div class="login-shell">
        <form class="login-card" @submit.prevent="handleSubmit">
            <template v-if="mode === 'checking'">
                <p class="login-hint">載入中…</p>
            </template>

            <template v-else>
                <div class="login-header">
                    <h1>{{ heading }}</h1>
                    <p class="login-hint">{{ hint }}</p>
                </div>
                <label>
                    {{ isSetup ? "新密碼" : "密碼" }}
                    <input
                        ref="passwordInput"
                        v-model="password"
                        type="password"
                        :autocomplete="isSetup ? 'new-password' : 'current-password'"
                        :placeholder="isSetup ? '至少 4 個字元' : '請輸入密碼'"
                    />
                </label>
                <label v-if="isSetup">
                    確認新密碼
                    <input
                        v-model="confirmPassword"
                        type="password"
                        autocomplete="new-password"
                        placeholder="再次輸入密碼"
                    />
                </label>
                <div v-if="!isSetup" class="login-options">
                    <label class="remember-me">
                        <input v-model="rememberMe" type="checkbox">
                        保持登入
                    </label>
                    <button type="button" class="forgot-link" @click="handleForgotPassword">
                        忘記密碼
                    </button>
                </div>
                <p v-if="error" class="login-error">{{ error }}</p>
                <button class="button primary login-submit" type="submit" :disabled="!canSubmit">
                    {{ submitLabel }}
                </button>
            </template>
        </form>
    </div>
</template>

<style scoped>
.login-shell {
    align-items: center;
    background:
        radial-gradient(circle at 85% 12%, rgba(183, 207, 255, 0.32), transparent 40%),
        linear-gradient(135deg, rgb(88, 88, 88), rgb(4, 22, 54));
    display: flex;
    justify-content: center;
    min-height: 100vh;
    padding: 24px;
}

.login-card {
    background: var(--surface);
    border-radius: 18px;
    box-shadow: 0 24px 70px rgba(5, 12, 24, 0.4);
    display: grid;
    gap: 18px;
    padding: 40px 34px;
    width: min(420px, 100%);
}

.login-header {
    text-align: center;
}

.login-card h1 {
    font-size: 1.85rem;
    margin: 0 0 10px;
}

.login-hint {
    color: var(--muted);
    font-size: 1rem;
    margin: 0;
}

.login-card label:not(.remember-me) {
    font-size: 0.92rem;
}

.login-card input[type="password"] {
    font-size: 1rem;
    min-height: 46px;
}

.login-options {
    align-items: center;
    display: flex;
    justify-content: space-between;
    margin-top: -4px;
}

.remember-me {
    align-items: center;
    color: var(--ink);
    display: flex;
    flex-direction: row;
    font-size: 0.92rem;
    font-weight: 500;
    gap: 8px;
}

.remember-me input {
    margin: 0;
    min-height: auto;
    width: auto;
}

.forgot-link {
    background: none;
    border: 0;
    color: var(--primary);
    cursor: pointer;
    font-size: 0.92rem;
    font-weight: 600;
    padding: 0;
}

.forgot-link:hover {
    text-decoration: underline;
}

.login-error {
    color: var(--red);
    font-size: 0.92rem;
    margin: 0;
}

.login-submit {
    font-size: 1.3rem;
    margin-top: 4px;
    padding: 13px 15px;
    width: 100%;
}
</style>
