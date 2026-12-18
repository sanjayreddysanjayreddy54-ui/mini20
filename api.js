import axios from "axios";
import { API_BASE_URL } from "./constants";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 10000,
});

// Request interceptor to automatically attach JWT token
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem("genbi_token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor for centralized error logging
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    // If token expired or unauthorized, clear storage if needed
    if (error?.response?.status === 401) {
      // Don't auto-clear on /api/auth/login attempts where invalid password returns 401
      if (!error.config.url.includes("/login")) {
        localStorage.removeItem("genbi_token");
      }
    }
    return Promise.reject(error);
  }
);

export default apiClient;
