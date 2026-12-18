import React, { useState, useEffect, useCallback } from "react";
import { Database, Plus, RefreshCw, AlertCircle } from "lucide-react";
import DatasetUploader from "./DatasetUploader";
import DatasetListTable from "./DatasetListTable";
import { getDatasets, deleteDataset } from "./datasetService";
import { useLanguage } from "./LanguageContext";
import { useNotifications } from "./NotificationContext";
import { useAssistant } from "./AssistantContext";
import BackButton from "./BackButton";

export function DatasetsPage() {
  const { t } = useLanguage();
  const { addNotification, refreshTrendingNotifications } = useNotifications();
  const { refreshDatasets } = useAssistant();
  const [datasets, setDatasets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchDatasets = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getDatasets();
      setDatasets(data);
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to load datasets.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDatasets();
  }, [fetchDatasets]);

  const handleUploadSuccess = (newDataset) => {
    setDatasets((prev) => [newDataset, ...prev]);
  };

  const handleDelete = async (datasetId, filename) => {
    const confirmDelete = window.confirm(
      `Are you sure you want to permanently delete '${filename}'? This cannot be undone.`
    );
    if (!confirmDelete) return;

    try {
      await deleteDataset(datasetId);
      setDatasets((prev) => prev.filter((d) => d.id !== datasetId));
      addNotification({
        title: "Dataset Deleted",
        message: `'${filename}' was permanently deleted.`,
        type: "warning",
      });
      refreshDatasets();
      refreshTrendingNotifications();
    } catch (err) {
      alert(err?.response?.data?.detail || "Failed to delete dataset.");
    }
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 mb-2">
            <BackButton fallback="/dashboard" />
            <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-brand-50 text-brand-700 text-xs font-semibold border border-brand-100">
              <Database className="w-3.5 h-3.5" />
              {t("datasetHub")}
            </div>
          </div>
          <h2 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
            {t("businessDatasets")}
          </h2>
          <p className="text-xs sm:text-sm text-slate-500 mt-1">
            {t("datasetsSubtitle")}
          </p>
        </div>

        <button
          onClick={fetchDatasets}
          disabled={loading}
          className="self-start sm:self-center inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold rounded-xl text-slate-700 bg-white hover:bg-slate-50 transition-colors border border-slate-200 shadow-sm disabled:opacity-50"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
          {t("refreshList")}
        </button>
      </div>

      {/* Error Alert */}
      {error && (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-sm flex items-center gap-2.5">
          <AlertCircle className="w-5 h-5 text-rose-600 shrink-0" />
          <span className="font-medium">{error}</span>
        </div>
      )}

      {/* Upload Component */}
      <DatasetUploader onUploadSuccess={handleUploadSuccess} />

      {/* Dataset Table */}
      <DatasetListTable
        datasets={datasets}
        loading={loading}
        onDelete={handleDelete}
      />
    </div>
  );
}

export default DatasetsPage;
