import apiClient from "./api";

/**
 * Fetches current health and connectivity status from FastAPI backend.
 * @returns {Promise<{ status: string, service: string, version: string, timestamp: string, environment: string }>}
 */
export async function getHealthStatus() {
  const response = await apiClient.get("/api/v1/health");
  return response.data;
}
