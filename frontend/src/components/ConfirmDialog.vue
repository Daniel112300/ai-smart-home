<script setup>
defineProps({
    open: Boolean,
    title: String,
    message: String,
});

defineEmits(["confirm", "cancel"]);
</script>

<template>
    <div v-if="open" class="dialog-backdrop" role="presentation" @click.self="$emit('cancel')">
        <section class="dialog" role="dialog" aria-modal="true" :aria-label="title">
            <div class="dialog-icon">!</div>
            <h2>{{ title }}</h2>
            <p>{{ message }}</p>
            <div class="dialog-actions">
                <button class="button secondary" @click="$emit('cancel')">取消</button>
                <button class="button primary" @click="$emit('confirm')">確認執行</button>
            </div>
        </section>
    </div>
</template>
