import { createRouter, createWebHistory } from "vue-router";


const routes = [
    { path: "/", name: "dashboard", component: () => import("../views/DashboardView.vue"), meta: { title: "Dashboard" } },
    { path: "/devices", name: "devices", component: () => import("../views/DevicesView.vue"), meta: { title: "Device" } },
    { path: "/automation", name: "automation", component: () => import("../views/AutomationView.vue"), meta: { title: "Automation" } },
    { path: "/history", name: "history", component: () => import("../views/HistoryView.vue"), meta: { title: "History" } },
    { path: "/ai-chat", name: "ai-chat", component: () => import("../views/AiChatView.vue"), meta: { title: "AI Chat" } },
    { path: "/settings", name: "settings", component: () => import("../views/SettingsView.vue"), meta: { title: "Settings" } },
    { path: "/system-status", name: "system-status", component: () => import("../views/SystemStatusView.vue"), meta: { title: "System Status" } },
    { path: "/:pathMatch(.*)*", name: "not-found", component: () => import("../views/NotFoundView.vue"), meta: { title: "Not Found" } },
];

export default createRouter({
    history: createWebHistory(),
    routes,
    scrollBehavior: () => ({ top: 0 }),
});
