<script setup>
import { computed, ref } from "vue";
import { useRoute, useRouter } from "vue-router";

import { logout } from "../utils/auth";

const route = useRoute();
const router = useRouter();
const navigationOpen = ref(false);
const systemMode = ref("auto");

function handleLogout() {
    logout();
    router.replace({ name: "login" });
}

const pageTitle = computed(() => route.meta.title || "AI Smart Home");
const navigation = [
    { to: "/", label: "首頁", icon: "⌂" },
    { to: "/devices", label: "設備", icon: "◫" },
    { to: "/automation", label: "自動化", icon: "↻" },
    { to: "/history", label: "活動紀錄", icon: "◷" },
    { to: "/ai-chat", label: "AI 助理", icon: "✦" },
    { to: "/system-status", label: "系統狀態", icon: "●" },
    { to: "/settings", label: "設定", icon: "⚙" },
];
</script>

<template>
    <div class="app-shell">
        <aside class="sidebar" :class="{ open: navigationOpen }">
            <div class="brand">
                <div class="brand-mark">AI</div>
                <div>
                    <strong>Smart Home</strong>
                    <small>智慧節能控制</small>
                </div>
            </div>
            <nav aria-label="主要導覽">
                <RouterLink
                    v-for="item in navigation"
                    :key="item.to"
                    :to="item.to"
                    @click="navigationOpen = false"
                >
                    <span class="nav-icon">{{ item.icon }}</span>
                    {{ item.label }}
                </RouterLink>
            </nav>
            <div class="sidebar-footer">
                <span>目前為模擬展示模式</span>
                <button type="button" class="logout-button" @click="handleLogout">登出</button>
            </div>
        </aside>
        <div v-if="navigationOpen" class="nav-backdrop" @click="navigationOpen = false"></div>
        <main class="main-shell">
            <header class="topbar">
                <button class="menu-button" aria-label="開啟導覽" @click="navigationOpen = !navigationOpen">☰</button>
                <div>
                    <p class="eyebrow">AI Smart Home</p>
                    <h1>{{ pageTitle }}</h1>
                </div>
                <div class="header-status">
                    <span>目前模式</span>
                    <StatusBadge :value="systemMode" />
                </div>
            </header>
            <div class="page-container">
                <RouterView />
            </div>
        </main>
    </div>
</template>

<style scoped>
.logout-button {
    background: var(--navy-soft);
    border: 1px solid #263148;
    border-radius: 8px;
    color: #dfe8f6;
    cursor: pointer;
    font-size: 0.72rem;
    font-weight: 600;
    padding: 6px 12px;
    transition: 160ms ease;
}

.logout-button:hover {
    background: #223052;
    color: white;
}
</style>
