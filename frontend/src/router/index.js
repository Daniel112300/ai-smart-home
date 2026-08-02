import { createRouter, createWebHistory } from "vue-router";

import AppLayout from "../layouts/AppLayout.vue";
import { isAuthenticated } from "../utils/auth";


const routes = [
    { path: "/login", name: "login", component: () => import("../views/LoginView.vue"), meta: { title: "登入", public: true } },
    {
        path: "/",
        component: AppLayout,
        children: [
            { path: "", name: "dashboard", component: () => import("../views/DashboardView.vue"), meta: { title: "首頁" } },
            { path: "devices", name: "devices", component: () => import("../views/DevicesView.vue"), meta: { title: "設備管理" } },
            { path: "automation", name: "automation", component: () => import("../views/AutomationView.vue"), meta: { title: "自動化" } },
            { path: "history", name: "history", component: () => import("../views/HistoryView.vue"), meta: { title: "活動紀錄" } },
            { path: "ai-chat", name: "ai-chat", component: () => import("../views/AiChatView.vue"), meta: { title: "AI 助理" } },
            { path: "settings", name: "settings", component: () => import("../views/SettingsView.vue"), meta: { title: "設定" } },
            { path: "settings/account", name: "account", component: () => import("../views/AccountView.vue"), meta: { title: "用戶資訊" } },
            { path: "system-status", name: "system-status", component: () => import("../views/SystemStatusView.vue"), meta: { title: "系統狀態" } },
            { path: ":pathMatch(.*)*", name: "not-found", component: () => import("../views/NotFoundView.vue"), meta: { title: "找不到頁面" } },
        ],
    },
];

const router = createRouter({
    history: createWebHistory(),
    routes,
    scrollBehavior: () => ({ top: 0 }),
});

router.beforeEach((to, _from, next) => {
    const authed = isAuthenticated();

    if (!to.meta.public && !authed) {
        next({
            name: "login",
            query: to.fullPath === "/" ? {} : { redirect: to.fullPath },
        });
        return;
    }

    if (to.name === "login" && authed) {
        next({ path: "/" });
        return;
    }

    next();
});

export default router;
