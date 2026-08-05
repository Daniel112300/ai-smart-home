<script setup>
defineProps({
    loading: Boolean,
    error: String,
    empty: Boolean,
    emptyText: {
        type: String,
        default: "目前沒有資料。",
    },
});

defineEmits(["retry"]);
</script>

<template>
    <div v-if="loading" class="state-panel">
        <span class="spinner" aria-hidden="true"></span>
        <p>正在載入資料…</p>
    </div>
    <div v-else-if="error" class="state-panel error-state">
        <strong>載入失敗</strong>
        <p>{{ error }}</p>
        <button class="button secondary" @click="$emit('retry')">重新載入</button>
    </div>
    <div v-else-if="empty" class="state-panel">
        <strong>沒有可顯示的內容</strong>
        <p>{{ emptyText }}</p>
    </div>
    <slot v-else></slot>
</template>
