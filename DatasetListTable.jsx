import React from "react";
import { Link } from "react-router-dom";
import { FileSpreadsheet, Eye, Activity, Trash2, Database, BarChart3, Table2 } from "lucide-react";
import { useLanguage } from "./LanguageContext";

function formatBytes(bytes) {
  if (!bytes || bytes === 0) return "0 B";
  const k = 1024;
  const sizes = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + " " + sizes[i];
}

export function DatasetListTable({ datasets, loading, onDelete }) {
  const { t } = useLanguage();
  if (loading) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center text-slate-500 text-sm">
        <div className="w-6 h-6 border-2 border-brand-600 border-t-transparent rounded-full animate-spin mx-auto mb-2" />
        Loading your datasets...
      </div>
    );
  }

  if (!datasets || datasets.length === 0) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center shadow-sm">
        <div className="w-12 h-12 rounded-2xl bg-slate-100 text-slate-400 flex items-center justify-center mx-auto mb-3">
          <Database className="w-6 h-6" />
        </div>
        <h4 className="text-base font-bold text-slate-800">{t("noDatasetsYet")}</h4>
        <p className="text-xs text-slate-500 max-w-sm mx-auto mt-1">
          Upload your first CSV or Excel file above to explore business dimensions, compute automated profiling, and inspect data health.
        </p>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
      <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
        <h3 className="font-bold text-slate-900 text-base">{t("yourDatasets")}</h3>
        <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-600">
          {datasets.length} {datasets.length === 1 ? "Dataset" : "Datasets"} Total
        </span>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm text-slate-600">
          <thead className="bg-slate-50 text-[11px] font-bold uppercase tracking-wider text-slate-500 border-b border-slate-200">
            <tr>
              <th className="px-6 py-3.5">{t("datasetName")}</th>
              <th className="px-6 py-3.5">{t("type")}</th>
              <th className="px-6 py-3.5">{t("rows")}</th>
              <th className="px-6 py-3.5">{t("columns")}</th>
              <th className="px-6 py-3.5">{t("size")}</th>
              <th className="px-6 py-3.5">{t("uploadDate")}</th>
              <th className="px-6 py-3.5 text-right">{t("actions")}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {datasets.map((ds) => (
              <tr key={ds.id} className="hover:bg-slate-50/70 transition-colors">
                <td className="px-6 py-4 font-semibold text-slate-900 flex items-center gap-2.5">
                  <FileSpreadsheet className="w-4 h-4 text-brand-600 shrink-0" />
                  <span className="truncate max-w-xs">{ds.filename}</span>
                </td>
                <td className="px-6 py-4">
                  <span
                    className={`inline-flex px-2 py-0.5 rounded text-[11px] font-bold uppercase tracking-wide border ${
                      ds.file_type === "csv"
                        ? "bg-amber-50 text-amber-700 border-amber-200"
                        : "bg-emerald-50 text-emerald-700 border-emerald-200"
                    }`}
                  >
                    {ds.file_type}
                  </span>
                </td>
                <td className="px-6 py-4 font-mono font-medium text-slate-800">
                  {ds.row_count.toLocaleString()}
                </td>
                <td className="px-6 py-4 font-mono font-medium text-slate-800">
                  {ds.column_count.toLocaleString()}
                </td>
                <td className="px-6 py-4 text-xs font-mono text-slate-500">
                  {formatBytes(ds.file_size)}
                </td>
                <td className="px-6 py-4 text-xs text-slate-500">
                  {new Date(ds.uploaded_at).toLocaleDateString()}
                </td>
                <td className="px-6 py-4 text-right">
                  <div className="flex items-center justify-end gap-2">
                    <Link
                      to={`/datasets/${ds.id}/dashboard`}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold shadow-sm transition-colors"
                      title="Open Interactive BI Dashboard"
                    >
                      <BarChart3 className="w-3.5 h-3.5" />
                      {t("biDashboardBtn")}
                    </Link>
                    <Link
                      to={`/datasets/${ds.id}/view`}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold shadow-sm transition-colors"
                      title="View full uploaded dataset"
                    >
                      <Table2 className="w-3.5 h-3.5" />
                      {t("viewBtn")}
                    </Link>
                    <Link
                      to={`/datasets/${ds.id}/profile`}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold shadow-sm transition-colors"
                      title="Profile Dataset - View automated statistics, column analysis, and data quality"
                    >
                      <Activity className="w-3.5 h-3.5" />
                      {t("profileDatasetBtn")}
                    </Link>
                    <Link
                      to={`/datasets/${ds.id}/preview`}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold transition-colors border border-slate-200"
                      title="Preview raw table rows"
                    >
                      <Eye className="w-3.5 h-3.5" />
                      {t("previewBtn")}
                    </Link>
                    <button
                      onClick={() => onDelete(ds.id, ds.filename)}
                      className="p-1.5 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 transition-colors"
                      title="Delete dataset"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default DatasetListTable;
