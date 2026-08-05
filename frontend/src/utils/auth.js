import { smartHomeService } from "../services/smartHomeService";

const AUTH_COOKIE_KEY = "ai-smart-home-auth";
const LEGACY_STORAGE_KEY = "ai-smart-home-auth";
const REMEMBER_MAX_AGE_SECONDS = 60 * 60 * 24 * 30;

function clearLegacyStorage() {
    sessionStorage.removeItem(LEGACY_STORAGE_KEY);
    localStorage.removeItem(LEGACY_STORAGE_KEY);
}

function readCookie(name) {
    const prefix = `${name}=`;
    return document.cookie
        .split(";")
        .map((part) => part.trim())
        .find((part) => part.startsWith(prefix))
        ?.slice(prefix.length);
}

function writeAuthCookie(remember) {
    const secure = window.location.protocol === "https:" ? "; Secure" : "";
    let value = `${AUTH_COOKIE_KEY}=true; Path=/; SameSite=Lax${secure}`;
    if (remember) {
        value += `; Max-Age=${REMEMBER_MAX_AGE_SECONDS}`;
    }
    document.cookie = value;
}

function clearAuthCookie() {
    const secure = window.location.protocol === "https:" ? "; Secure" : "";
    document.cookie = `${AUTH_COOKIE_KEY}=; Path=/; Max-Age=0; SameSite=Lax${secure}`;
}

export function isAuthenticated() {
    return readCookie(AUTH_COOKIE_KEY) === "true";
}

export async function isPasswordConfigured() {
    const response = await smartHomeService.authStatus();
    return Boolean(response.data?.configured);
}

export async function login(password, remember = false) {
    try {
        await smartHomeService.login(password);
        clearLegacyStorage();
        clearAuthCookie();
        writeAuthCookie(remember);
        return true;
    } catch {
        return false;
    }
}

export async function setupPassword(password) {
    await smartHomeService.setupPassword(password);
    clearLegacyStorage();
    clearAuthCookie();
    writeAuthCookie(false);
    return true;
}

export function logout() {
    clearLegacyStorage();
    clearAuthCookie();
}
