import { createRouter, createWebHistory } from "vue-router";


const routes = [
    { path: "/", name: "dashboard", component: () => import("../views/DashboardView.vue"), meta: { title: "首頁" } },
    { path: "/devices", name: "devices", component: () => import("../views/DevicesView.vue"), meta: { title: "設備管理" } },
    { path: "/automation", name: "automation", component: () => import("../views/AutomationView.vue"), meta: { title: "自動化" } },
    { path: "/history", name: "history", component: () => import("../views/HistoryView.vue"), meta: { title: "活動紀錄" } },
    { path: "/ai-chat", name: "ai-chat", component: () => import("../views/AiChatView.vue"), meta: { title: "AI 助理" } },
    { path: "/settings", name: "settings", component: () => import("../views/SettingsView.vue"), meta: { title: "設定" } },
    { path: "/system-status", name: "system-status", component: () => import("../views/SystemStatusView.vue"), meta: { title: "系統狀態" } },
    { path: "/:pathMatch(.*)*", name: "not-found", component: () => import("../views/NotFoundView.vue"), meta: { title: "找不到頁面" } },
];

export default createRouter({
    history: createWebHistory(),
    routes,
    scrollBehavior: () => ({ top: 0 }),
});
