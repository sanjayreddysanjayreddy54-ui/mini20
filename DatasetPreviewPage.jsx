import React, { useState, useEffect, useCallback } from "react";
import { useParams, Link } from "react-router-dom";
import { ArrowLeft, FileSpreadsheet, Activity, RefreshCw, AlertCircle, Database } from "lucide-react";
import { getDatasetPreview } from "./datasetService";
import BackButton from "./BackButton";

export function DatasetPreviewPage() {
  const { id } = useParams();
  const [preview, setPreview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchPreview = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getDatasetPreview(id);
      setPreview(data);
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to load dataset preview.");
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    fetchPreview();
  }, [fetchPreview]);

  if (loading) {
    return (
      <div className="min-h-[50vh] flex flex-col items-center justify-center space-y-2">
        <div className="w-8 h-8 border-3 border-brand-600 border-t-transparent rounded-full animate-spin" />
        <p className="text-sm font-semibold text-slate-700">Loading dataset preview...</p>
      </div>
    );
  }

  if (error || !preview) {
    return (
      <div className="max-w-xl mx-auto py-12 text-center space-y-4">
        <div className="w-12 h-12 rounded-2xl bg-rose-50 text-rose-600 flex items-center justify-center mx-auto">
          <AlertCircle className="w-6 h-6" />
        </div>
        <h3 className="text-lg font-bold text-slate-900">Preview Error</h3>
        <p className="text-sm text-slate-600">{error || "Could not load preview."}</p>
        <Link
          to="/datasets"
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-slate-900 text-white text-xs font-semibold"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to Datasets
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-8 pb-12">
      {/* Header Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pb-4 border-b border-slate-200">
        <div className="flex items-center gap-3">
          <BackButton iconOnly fallback={`/datasets/${id}/dashboard`} />
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-xl sm:text-2xl font-bold text-slate-900 tracking-tight flex items-center gap-2">
                <FileSpreadsheet className="w-6 h-6 text-brand-600" />
                {preview.filename}
              </h2>
              <span className="px-2 py-0.5 rounded text-[11px] font-bold uppercase tracking-wide bg-slate-100 text-slate-700 border border-slate-200">
                {preview.file_type}
              </span>
            </div>
            <p className="text-xs text-slate-500 mt-1">
              Displaying the first 10 rows of {preview.row_count.toLocaleString()} total records across {preview.column_count} columns.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          <Link
            to={`/datasets/${id}/profile`}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold rounded-xl text-white bg-brand-600 hover:bg-brand-700 shadow-md shadow-brand-500/20 transition-all"
            title="Profile this dataset"
          >
            <Activity className="w-3.5 h-3.5" />
            Profile Dataset
          </Link>
          <button
            onClick={fetchPreview}
            className="p-2 rounded-xl text-slate-600 hover:bg-slate-100 border border-slate-200 transition-colors"
            title="Refresh preview"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Raw Table Card */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
          <h3 className="font-bold text-slate-900 text-sm">First 10 Data Rows</h3>
          <span className="text-xs text-slate-400 font-mono">
            {preview.first_10_rows.length} rows loaded
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-700 font-mono">
            <thead className="bg-slate-50 text-[11px] font-bold uppercase tracking-wider text-slate-500 border-b border-slate-200 font-sans">
              <tr>
                <th className="px-4 py-3 text-slate-400">#</th>
                {preview.columns.map((col) => (
                  <th key={col} className="px-4 py-3 whitespace-nowrap">
                    <div>{col}</div>
                    <div className="text-[10px] text-brand-600 font-normal lowercase font-mono">
                      {preview.data_types[col]}
                    </div>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {preview.first_10_rows.map((row, idx) => (
                <tr key={idx} className="hover:bg-slate-50/70 transition-colors">
                  <td className="px-4 py-3 text-slate-400 font-sans">{idx + 1}</td>
                  {preview.columns.map((col) => {
                    const val = row[col];
                    return (
                      <td key={col} className="px-4 py-3 whitespace-nowrap">
                        {val === null || val === undefined ? (
                          <span className="text-slate-300 italic">null</span>
                        ) : (
                          String(val)
                        )}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

export default DatasetPreviewPage;
