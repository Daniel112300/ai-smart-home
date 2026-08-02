<script setup>
import { reactive, ref } from "vue";
import { useRouter } from "vue-router";

import { smartHomeService } from "../services/smartHomeService";

const router = useRouter();
const account = reactive({
    current_password: "",
    new_password: "",
    confirm_password: "",
});
const saving = ref(false);
const error = ref("");
const success = ref("");

async function changePassword() {
    error.value = "";
    success.value = "";
    if (!account.current_password || !account.new_password) {
        error.value = "請輸入目前密碼與新密碼。";
        return;
    }
    if (account.new_password.length < 4) {
        error.value = "新密碼至少需要 4 個字元。";
        return;
    }
    if (account.new_password !== account.confirm_password) {
        error.value = "兩次輸入的新密碼不一致。";
        return;
    }
    saving.value = true;
    try {
        await smartHomeService.changePassword(account.current_password, account.new_password);
        account.current_password = "";
        account.new_password = "";
        account.confirm_password = "";
        success.value = "密碼已更新，下次登入請使用新密碼。";
    } catch (requestError) {
        error.value = requestError.message;
    } finally {
        saving.value = false;
    }
}
</script>

<template>
    <div>
        <div class="page-intro">
            <div>
                <button type="button" class="text-link back-link" @click="router.push('/settings')">← 返回設定</button>
                <h2>用戶資訊</h2>
                <p>管理登入密碼。密碼以雜湊形式安全儲存於後端資料庫。</p>
            </div>
        </div>

        <form class="panel account-panel" @submit.prevent="changePassword">
            <p class="eyebrow">Password</p>
            <h2>更改密碼</h2>
            <div v-if="success" class="notice success-notice">{{ success }}</div>
            <div v-if="error" class="notice info-notice">{{ error }}</div>
            <div class="form-grid">
                <label>目前密碼
                    <input
                        v-model="account.current_password"
                        type="password"
                        autocomplete="current-password"
                        placeholder="請輸入目前密碼"
                    >
                </label>
                <label>新密碼
                    <input
                        v-model="account.new_password"
                        type="password"
                        autocomplete="new-password"
                        placeholder="至少 4 個字元"
                    >
                </label>
                <label>確認新密碼
                    <input
                        v-model="account.confirm_password"
                        type="password"
                        autocomplete="new-password"
                        placeholder="再次輸入新密碼"
                    >
                </label>
            </div>
            <button type="submit" class="button primary" :disabled="saving">
                {{ saving ? "更新中…" : "更新密碼" }}
            </button>
        </form>
    </div>
</template>

<style scoped>
.back-link {
    background: none;
    border: 0;
    cursor: pointer;
    display: inline-block;
    margin-bottom: 10px;
    padding: 0;
}

.account-panel {
    max-width: 520px;
}
</style>
