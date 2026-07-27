<script setup>
import { computed, ref } from "vue";
import { useRoute } from "vue-router";

import StatusBadge from "../components/StatusBadge.vue";


const route = useRoute();
const navigationOpen = ref(false);
const systemMode = ref("auto");

const pageTitle = computed(() => route.meta.title || "AI Smart Home");
const navigation = [
    { to: "/", label: "Dashboard", icon: "⌂" },
    { to: "/devices", label: "Device", icon: "◫" },
    { to: "/automation", label: "Automation", icon: "↻" },
    { to: "/history", label: "History", icon: "◷" },
    { to: "/ai-chat", label: "AI Chat", icon: "✦" },
    { to: "/system-status", label: "System Status", icon: "●" },
    { to: "/settings", label: "Settings", icon: "⚙" },
];
</script>

<template>
    <div class="app-shell">
        <aside class="sidebar" :class="{ open: navigationOpen }">
            <div class="brand">
                <div class="brand-mark">AI</div>
                <div>
                    <strong>Smart Home</strong>
                    <small>Energy Control</small>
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
                <span>展示模式</span>
                <StatusBadge value="mock" />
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
