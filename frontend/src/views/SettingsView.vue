<script setup>
import { onMounted, reactive, ref } from "vue";

import PageState from "../components/PageState.vue";
import StatusBadge from "../components/StatusBadge.vue";
import { smartHomeService } from "../services/smartHomeService";

const energy = reactive({
    monthly_budget: 0,
    electricity_price_per_kwh: 0,
    air_conditioner_power_w: 0,
    fan_power_w: 0,
    light_power_w: 0,
    billing_start_day: 1,
});
const comfort = reactive({
    preferred_temperature: 26,
    preferred_humidity: 60,
    sleep_temperature: 27,
    away_temperature: 29,
    auto_control: false,
    auto_suggest: true,
});
const providers = ref({});
const calendar = ref(null);
const weather = ref(null);
const loading = ref(true);
const saving = ref("");
const error = ref("");
const success = ref("");

async function load() {
    loading.value = true;
    error.value = "";
    try {
        const [energyResponse, comfortResponse, providerResponse] = await Promise.all([
            smartHomeService.energySettings(),
            smartHomeService.comfortSettings(),
            smartHomeService.providerStatus(),
        ]);
        Object.assign(energy, energyResponse.data);
        Object.assign(comfort, comfortResponse.data);
        providers.value = providerResponse.data;
        if (providers.value.calendar?.status !== "Disconnected") {
            calendar.value = (await smartHomeService.calendarToday()).data;
        }
        if (providers.value.weather?.status !== "Disconnected") {
            weather.value = (await smartHomeService.weatherCurrent()).data;
        }
    } catch (requestError) {
        error.value = requestError.message;
    } finally {
        loading.value = false;
    }
}

async function saveEnergy() {
    saving.value = "energy";
    try {
        const response = await smartHomeService.updateEnergySettings({
            monthly_budget: Number(energy.monthly_budget),
            electricity_price_per_kwh: Number(energy.electricity_price_per_kwh),
            air_conditioner_power_w: Number(energy.air_conditioner_power_w),
            fan_power_w: Number(energy.fan_power_w),
            light_power_w: Number(energy.light_power_w),
            billing_start_day: Number(energy.billing_start_day),
        });
        Object.assign(energy, response.data);
        success.value = "Energy Settings 已儲存。";
    } catch (requestError) {
        error.value = requestError.message;
    } finally {
        saving.value = "";
    }
}

async function saveComfort() {
    saving.value = "comfort";
    try {
        const response = await smartHomeService.updateComfortSettings({
            preferred_temperature: Number(comfort.preferred_temperature),
            preferred_humidity: Number(comfort.preferred_humidity),
            sleep_temperature: Number(comfort.sleep_temperature),
            away_temperature: Number(comfort.away_temperature),
            auto_control: Boolean(comfort.auto_control),
            auto_suggest: Boolean(comfort.auto_suggest),
        });
        Object.assign(comfort, response.data);
        success.value = "Comfort Settings 已儲存。";
    } catch (requestError) {
        error.value = requestError.message;
    } finally {
        saving.value = "";
    }
}

async function connectCalendar() {
    try {
        const response = await smartHomeService.calendarAuthUrl();
        window.location.assign(response.data.authorization_url);
    } catch (requestError) {
        error.value = requestError.message;
    }
}

onMounted(load);
</script>

<template>
    <PageState :loading="loading" :error="error" @retry="load">
        <div v-if="success" class="notice success-notice">{{ success }}</div>

        <section class="panel settings-menu">
            <RouterLink class="settings-menu-item" to="/settings/account">
                <div>
                    <strong>用戶資訊</strong>
                    <small>更改登入密碼</small>
                </div>
                <span aria-hidden="true">›</span>
            </RouterLink>
        </section>

        <div class="settings-grid">
            <form class="panel" @submit.prevent="saveEnergy">
                <p class="eyebrow">Energy</p>
                <h2>Energy Settings</h2>
                <div class="form-grid">
                    <label>每月電費預算<input v-model="energy.monthly_budget" type="number" min="0" step="1"></label>
                    <label>每度電價格<input v-model="energy.electricity_price_per_kwh" type="number" min="0" step="0.01"></label>
                    <label>冷氣功率 (W)<input v-model="energy.air_conditioner_power_w" type="number" min="0"></label>
                    <label>風扇功率 (W)<input v-model="energy.fan_power_w" type="number" min="0"></label>
                    <label>燈具功率 (W)<input v-model="energy.light_power_w" type="number" min="0"></label>
                    <label>Billing Start Day<input v-model="energy.billing_start_day" type="number" min="1" max="28"></label>
                </div>
                <button class="button primary" :disabled="Boolean(saving)">
                    {{ saving === "energy" ? "儲存中…" : "儲存 Energy Settings" }}
                </button>
            </form>

            <form class="panel" @submit.prevent="saveComfort">
                <p class="eyebrow">Comfort</p>
                <h2>Comfort Settings</h2>
                <div class="form-grid">
                    <label>Preferred Temperature<input v-model="comfort.preferred_temperature" type="number" min="16" max="35" step="0.5"></label>
                    <label>Preferred Humidity<input v-model="comfort.preferred_humidity" type="number" min="0" max="100"></label>
                    <label>Sleep Temperature<input v-model="comfort.sleep_temperature" type="number" min="16" max="35" step="0.5"></label>
                    <label>Away Temperature<input v-model="comfort.away_temperature" type="number" min="16" max="35" step="0.5"></label>
                    <label><input v-model="comfort.auto_control" type="checkbox"> Auto Control</label>
                    <label><input v-model="comfort.auto_suggest" type="checkbox"> Auto Suggest</label>
                </div>
                <button class="button primary" :disabled="Boolean(saving)">
                    {{ saving === "comfort" ? "儲存中…" : "儲存 Comfort Settings" }}
                </button>
            </form>

            <section class="panel">
                <p class="eyebrow">Calendar</p>
                <h2>Google Calendar</h2>
                <StatusBadge :value="providers.calendar?.status || 'unknown'" />
                <p>Provider：{{ providers.calendar?.provider }}</p>
                <p>今日狀態：{{ calendar?.today_status || "尚無資料" }}</p>
                <p>下一個事件：{{ calendar?.next_event?.title || "尚無行程" }}</p>
                <button
                    v-if="providers.calendar?.provider === 'google' && providers.calendar?.status === 'Disconnected'"
                    class="button primary"
                    @click="connectCalendar"
                >登入 Google</button>
            </section>

            <section class="panel">
                <p class="eyebrow">Weather</p>
                <h2>目前天氣</h2>
                <StatusBadge :value="providers.weather?.status || 'unknown'" />
                <p>Provider：{{ providers.weather?.provider }}</p>
                <p>{{ weather?.temperature ?? "—" }} °C／體感 {{ weather?.feels_like ?? "—" }} °C</p>
                <p>降雨機率：{{ weather?.rain_probability ?? "—" }}%</p>
                <p v-if="weather?.heat_warning" class="inline-error">高溫警示</p>
            </section>

            <section class="panel">
                <p class="eyebrow">Provider Status</p>
                <h2>Connections</h2>
                <dl class="settings-list">
                    <div v-for="(item, key) in providers" :key="key">
                        <dt>{{ key.toUpperCase() }}</dt>
                        <dd><StatusBadge :value="item.status" /> {{ item.provider }}</dd>
                    </div>
                </dl>
            </section>
        </div>
    </PageState>
</template>

<style scoped>
.settings-menu {
    margin-bottom: 24px;
}

.settings-menu-item {
    align-items: center;
    background: var(--surface-soft);
    border: 1px solid var(--line);
    border-radius: 12px;
    color: inherit;
    display: flex;
    justify-content: space-between;
    margin-top: 16px;
    padding: 16px 18px;
    text-decoration: none;
    transition: 160ms ease;
}

.settings-menu-item:hover {
    border-color: #a9c4fa;
    background: #edf4ff;
}

.settings-menu-item strong,
.settings-menu-item small {
    display: block;
}

.settings-menu-item small {
    color: var(--muted);
    font-size: 0.75rem;
    margin-top: 4px;
}

.settings-menu-item > span {
    color: var(--muted);
    font-size: 1.4rem;
    line-height: 1;
}
</style>
