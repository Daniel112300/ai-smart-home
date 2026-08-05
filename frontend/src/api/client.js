import axios from "axios";


export const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || "http://localhost:5000/api/v1";

const apiClient = axios.create({
    baseURL: apiBaseUrl,
    timeout: 8000,
    headers: {
        "Content-Type": "application/json",
    },
});

apiClient.interceptors.response.use(
    (response) => response.data,
    (error) => {
        const payload = error.response?.data;
        const normalizedError = new Error(payload?.message || "無法連接 Backend，請確認 Flask 是否已啟動。");
        normalizedError.code = payload?.error?.code || "NETWORK_ERROR";
        normalizedError.status = error.response?.status;
        return Promise.reject(normalizedError);
    },
);

export default apiClient;
