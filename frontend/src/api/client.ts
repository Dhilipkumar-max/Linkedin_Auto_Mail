import axios from "axios";

export const apiClient = axios.create({
  baseURL: "/api/v1", // Will be proxied by Vite
  timeout: 10000,
  headers: {
    "Content-Type": "application/json",
  },
});

// Interceptor to attach X-User-Role (Mocking auth for this phase)
apiClient.interceptors.request.use(
  (config) => {
    const mockRole = localStorage.getItem("X-User-Role") || "VIEWER";
    config.headers["X-User-Role"] = mockRole;
    return config;
  },
  (error) => Promise.reject(error)
);

// Interceptor for global error handling
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response) {
      console.error("API Error:", error.response.data);
      // We could trigger a toast notification event here
    } else {
      console.error("Network Error:", error.message);
    }
    return Promise.reject(error);
  }
);
