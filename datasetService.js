import apiClient from "./api";

/**
 * Service for dataset upload, metadata retrieval, preview, profiling, and deletion.
 */

export async function uploadDataset(file, onUploadProgress) {
  const formData = new FormData();
  formData.append("file", file);

  const response = await apiClient.post("/api/datasets/upload", formData, {
    headers: {
      "Content-Type": "multipart/form-data",
    },
    onUploadProgress: (progressEvent) => {
      if (onUploadProgress && progressEvent.total) {
        const percentCompleted = Math.round(
          (progressEvent.loaded * 100) / progressEvent.total
        );
        onUploadProgress(percentCompleted);
      }
    },
  });

  return response.data;
}

export async function getDatasets() {
  const response = await apiClient.get("/api/datasets");
  return response.data;
}

export async function getDatasetById(datasetId) {
  const response = await apiClient.get(`/api/datasets/${datasetId}`);
  return response.data;
}

export async function getDatasetPreview(datasetId) {
  const response = await apiClient.get(`/api/datasets/${datasetId}/preview`);
  return response.data;
}

export async function getDatasetRows(datasetId, { page = 1, pageSize = 50, search = "" } = {}) {
  const response = await apiClient.get(`/api/datasets/${datasetId}/rows`, {
    params: { page, page_size: pageSize, search },
  });
  return response.data;
}

export async function deleteDataset(datasetId) {
  const response = await apiClient.delete(`/api/datasets/${datasetId}`);
  return response.data;
}

// =====================================================================
// Phase 4: Automated Dataset Profiling APIs
// =====================================================================

export async function getDatasetProfile(datasetId, refresh = false) {
  const response = await apiClient.get(`/api/datasets/${datasetId}/profile`, {
    params: { refresh },
  });
  return response.data;
}

export async function getDatasetColumns(datasetId) {
  const response = await apiClient.get(`/api/datasets/${datasetId}/columns`);
  return response.data;
}

export async function getDatasetStatistics(datasetId) {
  const response = await apiClient.get(`/api/datasets/${datasetId}/statistics`);
  return response.data;
}

export async function getDatasetQuality(datasetId) {
  const response = await apiClient.get(`/api/datasets/${datasetId}/quality`);
  return response.data;
}

// =====================================================================
// Phase 6/7: Analytics & Interactive BI Dashboard APIs
// =====================================================================

export async function analyzeDataset(datasetId) {
  const response = await apiClient.post(`/api/v1/analytics/${datasetId}/analyze`);
  return response.data;
}

export async function getTrendingNotifications(limit = 5) {
  const response = await apiClient.get("/api/datasets/notifications/trending", {
    params: { limit },
  });
  return response.data;
}

// =====================================================================
// Phase 8: Natural-Language AI Assistant & History APIs
// =====================================================================

export async function getAssistantStatus() {
  const response = await apiClient.get("/api/v1/assistant/status");
  return response.data;
}

export async function askDatasetQuestion(datasetId, question, language = "en", currency = "USD") {
  const response = await apiClient.post(
    `/api/v1/assistant/${datasetId}/ask`,
    {
      question,
      language,
      currency,
    },
    { timeout: 30000 }
  );
  return response.data;
}

export async function getAssistantHistory({ datasetId = null, search = "", limit = 100 } = {}) {
  const params = { limit };
  if (datasetId) params.dataset_id = datasetId;
  if (search && search.trim()) params.search = search.trim();
  const response = await apiClient.get("/api/v1/assistant/history", { params });
  return response.data;
}

export async function saveSearchHistory({ datasetId, query, matchedRows = 0 }) {
  const response = await apiClient.post("/api/v1/assistant/history/search", {
    dataset_id: Number(datasetId),
    query,
    matched_rows: matchedRows,
  });
  return response.data;
}

export async function deleteAssistantHistoryItem(historyId) {
  const response = await apiClient.delete(`/api/v1/assistant/history/${historyId}`);
  return response.data;
}

export async function clearAssistantHistory(datasetId = null) {
  const params = {};
  if (datasetId) params.dataset_id = datasetId;
  const response = await apiClient.delete("/api/v1/assistant/history", { params });
  return response.data;
}

export async function synthesizeAssistantAudio(text, language = "en") {
  const response = await apiClient.post(
    "/api/v1/assistant/tts",
    { text, language },
    { responseType: "blob", timeout: 30000 }
  );
  return response.data;
}
