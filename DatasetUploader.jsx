import React, { useState, useRef } from "react";
import { UploadCloud, FileSpreadsheet, AlertCircle, CheckCircle2 } from "lucide-react";
import { uploadDataset } from "./datasetService";
import { useLanguage } from "./LanguageContext";
import { useNotifications } from "./NotificationContext";
import { useAssistant } from "./AssistantContext";

export function DatasetUploader({ onUploadSuccess }) {
  const { t } = useLanguage();
  const { addNotification, refreshTrendingNotifications } = useNotifications();
  const { refreshDatasets } = useAssistant();
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [error, setError] = useState(null);
  const [successMessage, setSuccessMessage] = useState(null);
  const fileInputRef = useRef(null);

  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    setIsDragging(false);
  };

  const validateAndUpload = async (file) => {
    setError(null);
    setSuccessMessage(null);

    if (!file) return;

    const allowedExtensions = [".csv", ".xlsx", ".xls"];
    const ext = "." + file.name.split(".").pop().toLowerCase();

    if (!allowedExtensions.includes(ext)) {
      setError(`Unsupported file type '${ext}'. Please upload a CSV or Excel (.xlsx, .xls) file.`);
      return;
    }

    const maxSize = 1024 * 1024 * 1024 * 1024; // 1TB
    if (file.size > maxSize) {
      setError(`File size exceeds 1TB maximum limit. (Selected: ${(file.size / (1024 * 1024 * 1024 * 1024)).toFixed(2)}TB)`);
      return;
    }

    if (file.size === 0) {
      setError("The selected file is empty (0 bytes).");
      return;
    }

    setIsUploading(true);
    setUploadProgress(0);

    try {
      const dataset = await uploadDataset(file, (progress) => {
        setUploadProgress(progress);
      });
      setSuccessMessage(`Dataset '${dataset.filename}' uploaded successfully! (${dataset.row_count} rows, ${dataset.column_count} columns)`);
      addNotification({
        title: "Dataset Uploaded",
        message: `'${dataset.filename}' (${dataset.row_count.toLocaleString()} rows, ${dataset.column_count} columns) is ready for viewing and BI analysis.`,
        type: "success",
        datasetId: dataset.id,
      });
      refreshDatasets();
      refreshTrendingNotifications();
      if (onUploadSuccess) {
        onUploadSuccess(dataset);
      }
    } catch (err) {
      const message =
        err?.response?.data?.detail ||
        err?.message ||
        "Upload failed. Please check the file and try again.";
      setError(message);
    } finally {
      setIsUploading(false);
      setUploadProgress(0);
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    const files = e.dataTransfer.files;
    if (files.length > 0) {
      validateAndUpload(files[0]);
    }
  };

  const handleFileChange = (e) => {
    const files = e.target.files;
    if (files && files.length > 0) {
      validateAndUpload(files[0]);
    }
  };

  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
      <div className="flex items-center justify-between pb-3 border-b border-slate-100">
        <div>
          <h3 className="font-bold text-slate-900 text-base">{t("uploadDataset")}</h3>
          <p className="text-xs text-slate-500 mt-0.5">
            {t("uploadSubtitle")}
          </p>
        </div>
      </div>

      {/* Dropzone */}
      <div
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        onClick={() => !isUploading && fileInputRef.current?.click()}
        className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-all flex flex-col items-center justify-center ${
          isDragging
            ? "border-brand-500 bg-brand-50/60"
            : "border-slate-300 hover:border-brand-400 hover:bg-slate-50/60"
        } ${isUploading ? "opacity-60 pointer-events-none" : ""}`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".csv,.xlsx,.xls"
          onChange={handleFileChange}
          className="hidden"
        />

        <div className="w-12 h-12 rounded-2xl bg-brand-50 text-brand-600 flex items-center justify-center mb-3 shadow-inner">
          <UploadCloud className="w-6 h-6" />
        </div>

        <p className="text-sm font-semibold text-slate-800">
          {t("dragDrop")}
        </p>
        <p className="text-xs text-slate-500 mt-1">
          Supported file formats: <code className="font-mono font-semibold text-slate-700">.csv</code>, <code className="font-mono font-semibold text-slate-700">.xlsx</code>, <code className="font-mono font-semibold text-slate-700">.xls</code>
        </p>

        {/* Upload Progress Bar */}
        {isUploading && (
          <div className="w-full max-w-xs mt-4 space-y-1.5">
            <div className="flex justify-between text-xs font-semibold text-slate-600">
              <span>Uploading & Parsing...</span>
              <span>{uploadProgress}%</span>
            </div>
            <div className="w-full bg-slate-200 h-2 rounded-full overflow-hidden">
              <div
                className="bg-brand-600 h-2 transition-all duration-200 rounded-full"
                style={{ width: `${uploadProgress}%` }}
              />
            </div>
          </div>
        )}
      </div>

      {/* Error Message */}
      {error && (
        <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
          <span className="font-medium">{error}</span>
        </div>
      )}

      {/* Success Message */}
      {successMessage && (
        <div className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
          <span className="font-medium">{successMessage}</span>
        </div>
      )}
    </div>
  );
}

export default DatasetUploader;
