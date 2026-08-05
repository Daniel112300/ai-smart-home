<script setup>
import { computed } from "vue";


const props = defineProps({
    value: {
        type: [String, Boolean],
        required: true,
    },
});

const text = computed(() => {
    if (props.value === true) return "開啟";
    if (props.value === false) return "關閉";
    const labels = {
        online: "已連線",
        offline: "離線",
        on: "開啟",
        off: "關閉",
        auto: "自動",
        manual: "手動",
        error: "異常",
        success: "成功",
        warning: "提醒",
        mock: "模擬模式",
        unknown: "狀態確認中",
        not_connected: "未連線",
        not_configured: "未設定",
        development_host: "開發環境",
        active: "使用中",
        draft: "草稿",
        testing: "測試中",
        failed: "失敗",
        disabled: "已停用",
        stale: "資料待更新",
        invalid: "資料異常",
        degraded: "部分功能受限",
    };
    return labels[props.value] || props.value;
});

const tone = computed(() => {
    if (["online", "on", "auto", "success", "active", true].includes(props.value)) return "positive";
    if (["offline", "error", "failed", "disabled", "invalid", false].includes(props.value)) return "negative";
    if (["warning", "mock", "development_host", "draft", "testing", "stale", "degraded"].includes(props.value)) return "warning";
    if (["unknown", "not_connected", "not_configured"].includes(props.value)) return "neutral";
    return "neutral";
});
</script>

<template>
    <span class="status-badge" :class="`status-${tone}`">
        <span class="status-dot" aria-hidden="true"></span>
        {{ text }}
    </span>
</template>
