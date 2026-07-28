<script setup>
import { computed } from "vue";


const props = defineProps({
    value: {
        type: [String, Boolean],
        required: true,
    },
});

const text = computed(() => {
    if (props.value === true) return "On";
    if (props.value === false) return "Off";
    const labels = {
        online: "Online",
        offline: "Offline",
        on: "On",
        off: "Off",
        auto: "Auto",
        manual: "Manual",
        error: "Error",
        success: "Success",
        warning: "Warning",
        mock: "Mock",
        unknown: "Unknown",
        not_connected: "Not Connected",
        development_host: "Development",
        active: "Active",
        draft: "Draft",
        testing: "Testing",
        failed: "Failed",
        disabled: "Disabled",
        stale: "Stale",
        invalid: "Invalid",
        degraded: "Degraded",
    };
    return labels[props.value] || props.value;
});

const tone = computed(() => {
    if (["online", "on", "auto", "success", "active", true].includes(props.value)) return "positive";
    if (["offline", "error", "failed", "disabled", "invalid", false].includes(props.value)) return "negative";
    if (["warning", "mock", "development_host", "draft", "testing", "stale", "degraded"].includes(props.value)) return "warning";
    if (["unknown", "not_connected"].includes(props.value)) return "neutral";
    return "neutral";
});
</script>

<template>
    <span class="status-badge" :class="`status-${tone}`">
        <span class="status-dot" aria-hidden="true"></span>
        {{ text }}
    </span>
</template>
