import React, { useState, useEffect, useCallback } from "react";
import { useParams, Link } from "react-router-dom";
import {
  ArrowLeft,
  Bot,
  FileSpreadsheet,
  RefreshCw,
  Eye,
  Layers,
  Hash,
  Calendar,
  AlertCircle,
  AlertTriangle,
  Calculator,
  ChevronRight,
  Copy,
  Database,
  Clock,
  ShieldCheck,
  Table2,
  X,
} from "lucide-react";
import { getDatasetProfile } from "./datasetService";
import { useLanguage } from "./LanguageContext";
import { useAssistant } from "./AssistantContext";
import BackButton from "./BackButton";
import PopoutSheetModal from "./PopoutSheetModal";
import DataQualityCard from "./DataQualityCard";
import QualityWarningsBanner from "./QualityWarningsBanner";
import ColumnOverviewTable from "./ColumnOverviewTable";
import NumericStatsTable from "./NumericStatsTable";
import CategoricalDistributionCard from "./CategoricalDistributionCard";
import DateSummaryCard from "./DateSummaryCard";

function formatBytes(bytes) {
  if (!bytes || bytes === 0) return "0 B";
  const k = 1024;
  const sizes = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + " " + sizes[i];
}

export function DatasetProfilePage() {
  const { id } = useParams();
  const { t } = useLanguage();
  const { openAssistant } = useAssistant();
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState(null);
  const [activeSheet, setActiveSheet] = useState(null); // "quality" | "columns" | "numeric" | "categorical" | "dates" | null

  const fetchProfile = useCallback(
    async (isRefresh = false) => {
      if (isRefresh) setRefreshing(true);
      else setLoading(true);
      setError(null);

      try {
        const data = await getDatasetProfile(id, isRefresh);
        setProfile(data);
      } catch (err) {
        setError(
          err?.response?.data?.detail ||
            "Failed to generate dataset profile. Please verify that the dataset exists and you have permission to access it."
        );
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    [id]
  );

  useEffect(() => {
    fetchProfile();
  }, [fetchProfile]);

  if (loading) {
    return (
      <div className="min-h-[60vh] flex flex-col items-center justify-center space-y-3">
        <div className="w-8 h-8 border-3 border-brand-600 border-t-transparent rounded-full animate-spin" />
        <p className="text-sm font-semibold text-slate-700">Analyzing dataset & computing profile...</p>
        <p className="text-xs text-slate-400">Evaluating data hygiene, numeric statistics, and column distributions.</p>
      </div>
    );
  }

  if (error || !profile) {
    return (
      <div className="max-w-2xl mx-auto py-12 space-y-4 text-center">
        <div className="w-12 h-12 rounded-2xl bg-rose-50 text-rose-600 flex items-center justify-center mx-auto mb-2">
          <AlertCircle className="w-6 h-6" />
        </div>
        <h3 className="text-lg font-bold text-slate-900">Profiling Error</h3>
        <p className="text-sm text-slate-600 max-w-md mx-auto">{error || "Dataset could not be loaded."}</p>
        <div className="pt-2">
          <Link
            to="/datasets"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-slate-900 text-white text-xs font-semibold hover:bg-slate-800 transition-colors shadow-sm"
          >
            <ArrowLeft className="w-4 h-4" />
            Back to Datasets
          </Link>
        </div>
      </div>
    );
  }

  if (profile.row_count === 0) {
    return (
      <div className="max-w-2xl mx-auto py-12 space-y-4 text-center">
        <div className="w-12 h-12 rounded-2xl bg-amber-50 text-amber-600 flex items-center justify-center mx-auto mb-2">
          <AlertCircle className="w-6 h-6" />
        </div>
        <h3 className="text-lg font-bold text-slate-900">Empty Dataset</h3>
        <p className="text-sm text-slate-600 max-w-md mx-auto">
          The selected dataset &quot;{profile.filename}&quot; does not contain any data rows to profile. Please upload a dataset with data records.
        </p>
        <div className="pt-2">
          <Link
            to="/datasets"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-slate-900 text-white text-xs font-semibold hover:bg-slate-800 transition-colors shadow-sm"
          >
            <ArrowLeft className="w-4 h-4" />
            Back to Datasets
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8 pb-12">
      {/* Top Breadcrumb & Actions Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pb-4 border-b border-slate-200">
        <div className="flex items-center gap-3">
          <BackButton iconOnly fallback={`/datasets/${id}/dashboard`} />
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-xl sm:text-2xl font-bold text-slate-900 tracking-tight flex items-center gap-2">
                <FileSpreadsheet className="w-6 h-6 text-brand-600" />
                {profile.filename}
              </h2>
              <span
                className={`inline-flex px-2 py-0.5 rounded text-[11px] font-bold uppercase tracking-wide border ${
                  profile.file_type === "csv"
                    ? "bg-amber-50 text-amber-700 border-amber-200"
                    : "bg-emerald-50 text-emerald-700 border-emerald-200"
                }`}
              >
                {profile.file_type}
              </span>
            </div>
            <div className="flex flex-wrap items-center gap-3 text-xs text-slate-500 mt-1">
              <span>Size: {formatBytes(profile.file_size)}</span>
              <span>&bull;</span>
              <span>Uploaded: {new Date(profile.uploaded_at).toLocaleDateString()}</span>
              <span>&bull;</span>
              <span className="flex items-center gap-1 text-slate-400">
                <Clock className="w-3 h-3" />
                Analyzed: {new Date(profile.analyzed_at).toLocaleTimeString()}
              </span>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          <Link
            to={`/datasets/${id}/preview`}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold rounded-xl text-slate-700 bg-white hover:bg-slate-50 border border-slate-200 shadow-sm transition-colors"
          >
            <Eye className="w-3.5 h-3.5 text-slate-500" />
            {t("rawTablePreview")}
          </Link>
          <button
            onClick={() => fetchProfile(true)}
            disabled={refreshing}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold rounded-xl text-brand-700 bg-brand-50 hover:bg-brand-100 border border-brand-200 shadow-sm transition-colors disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${refreshing ? "animate-spin" : ""}`} />
            {t("reAnalyzeProfile")}
          </button>
        </div>
      </div>

      {/* Dataset Summary KPI Cards */}
      <div className="space-y-3">
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          {/* Rows */}
          <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-1">
            <div className="flex items-center justify-between text-xs font-semibold text-slate-500 uppercase tracking-wider">
              <span>Total Rows</span>
              <Database className="w-4 h-4 text-brand-600" />
            </div>
            <p className="text-2xl font-black text-slate-900">{profile.row_count.toLocaleString()}</p>
            <span className="text-[11px] text-slate-400">Records in dataset</span>
          </div>

          {/* Columns */}
          <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-1">
            <div className="flex items-center justify-between text-xs font-semibold text-slate-500 uppercase tracking-wider">
              <span>Total Columns</span>
              <Layers className="w-4 h-4 text-purple-600" />
            </div>
            <p className="text-2xl font-black text-slate-900">{profile.column_count.toLocaleString()}</p>
            <span className="text-[11px] text-slate-400">Attributes detected</span>
          </div>

          {/* Missing Values */}
          <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-1">
            <div className="flex items-center justify-between text-xs font-semibold text-slate-500 uppercase tracking-wider">
              <span>Missing Values</span>
              <AlertTriangle className={`w-4 h-4 ${profile.quality.total_missing_cells > 0 ? "text-amber-500" : "text-emerald-500"}`} />
            </div>
            <p className="text-2xl font-black text-slate-900">{profile.quality.total_missing_cells.toLocaleString()}</p>
            <span className={`text-[11px] font-medium ${profile.quality.overall_missing_percentage > 0 ? "text-amber-600" : "text-emerald-600"}`}>
              {profile.quality.overall_missing_percentage}% of total cells
            </span>
          </div>

          {/* Duplicate Rows */}
          <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-1">
            <div className="flex items-center justify-between text-xs font-semibold text-slate-500 uppercase tracking-wider">
              <span>Duplicate Rows</span>
              <Copy className={`w-4 h-4 ${profile.quality.duplicate_rows > 0 ? "text-rose-500" : "text-emerald-500"}`} />
            </div>
            <p className="text-2xl font-black text-slate-900">{profile.quality.duplicate_rows.toLocaleString()}</p>
            <span className={`text-[11px] font-medium ${profile.quality.duplicate_percentage > 0 ? "text-rose-600" : "text-emerald-600"}`}>
              {profile.quality.duplicate_percentage}% of total records
            </span>
          </div>
        </div>

        {/* Feature Type Breakdown Pills */}
        <div className="flex flex-wrap items-center gap-2 pt-1">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-blue-50 text-blue-700 border border-blue-200 text-xs font-medium">
            <Hash className="w-3.5 h-3.5 text-blue-500" />
            <strong className="font-semibold">{profile.numeric_columns.length}</strong> Numeric Columns
          </span>
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200 text-xs font-medium">
            <Layers className="w-3.5 h-3.5 text-indigo-500" />
            <strong className="font-semibold">{profile.categorical_columns.length}</strong> Categorical Columns
          </span>
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 text-xs font-medium">
            <Calendar className="w-3.5 h-3.5 text-emerald-500" />
            <strong className="font-semibold">{profile.date_columns.length}</strong> Date/Time Columns
          </span>
        </div>
      </div>

      {/* Separate Profile Analysis Sheets */}
      <section className="space-y-4">
        <div>
          <h3 className="text-base font-bold text-slate-900">Profile Analysis Sheets</h3>
          <p className="text-xs text-slate-500 mt-0.5">
            Select any option below to open its dedicated popout sheet.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {[
            {
              key: "quality",
              title: t("dataQualityTitle"),
              subtitle: `Score: ${profile.quality.score}/100 (${profile.quality.grade})`,
              icon: ShieldCheck,
              color: "text-emerald-600 bg-emerald-50 border-emerald-200",
            },
            {
              key: "columns",
              title: t("columnOverviewTitle"),
              subtitle: `${profile.columns.length} columns profiled`,
              icon: Table2,
              color: "text-brand-600 bg-brand-50 border-brand-200",
            },
            {
              key: "numeric",
              title: t("numericSummaryTitle"),
              subtitle: `${profile.statistics.length} numeric ${profile.statistics.length === 1 ? "column" : "columns"}`,
              icon: Calculator,
              color: "text-blue-600 bg-blue-50 border-blue-200",
            },
            {
              key: "categorical",
              title: t("categoricalDistTitle"),
              subtitle: `${profile.categorical_summary.length} categorical ${profile.categorical_summary.length === 1 ? "column" : "columns"}`,
              icon: Layers,
              color: "text-purple-600 bg-purple-50 border-purple-200",
            },
            {
              key: "dates",
              title: "Date Range Summary",
              subtitle: `${profile.date_summary.length} date ${profile.date_summary.length === 1 ? "column" : "columns"}`,
              icon: Calendar,
              color: "text-indigo-600 bg-indigo-50 border-indigo-200",
            },
          ].map((sheet) => {
            const Icon = sheet.icon;
            return (
              <button
                key={sheet.key}
                type="button"
                onClick={() => setActiveSheet(sheet.key)}
                className="text-left bg-white rounded-2xl border border-slate-200 p-5 shadow-sm hover:border-brand-400 hover:shadow-md transition-all flex items-center justify-between gap-3 group"
              >
                <div className="flex items-center gap-3.5 min-w-0">
                  <div className={`w-11 h-11 rounded-xl border flex items-center justify-center shrink-0 ${sheet.color}`}>
                    <Icon className="w-5 h-5" />
                  </div>
                  <div className="min-w-0">
                    <h4 className="text-sm font-bold text-slate-900 group-hover:text-brand-600 truncate">
                      {sheet.title}
                    </h4>
                    <p className="text-xs text-slate-500 truncate mt-0.5">{sheet.subtitle}</p>
                  </div>
                </div>
                <ChevronRight className="w-4 h-4 text-slate-400 group-hover:text-brand-600 shrink-0 transition-transform group-hover:translate-x-0.5" />
              </button>
            );
          })}
        </div>
      </section>

      {/* Popout Sheet Modal docked on Left Side beside Right-Side AI Assistant */}
      <PopoutSheetModal
        isOpen={Boolean(activeSheet)}
        onClose={() => setActiveSheet(null)}
        datasetId={id}
        maxWidth="max-w-5xl"
      >
        <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between gap-3 bg-slate-50/80">
          <div>
            <h3 className="text-base font-bold text-slate-900">
              {activeSheet === "quality" && t("dataQualityTitle")}
              {activeSheet === "columns" && t("columnOverviewTitle")}
              {activeSheet === "numeric" && t("numericSummaryTitle")}
              {activeSheet === "categorical" && t("categoricalDistTitle")}
              {activeSheet === "dates" && "Date Range Summary"}
            </h3>
            <p className="text-xs text-slate-500">{profile.filename}</p>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => openAssistant({ datasetId: id, tab: "chat", side: "right" })}
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl bg-brand-50 hover:bg-brand-100 text-brand-700 border border-brand-200 text-xs font-semibold transition-colors"
              title="Ask AI Assistant about this profile sheet"
            >
              <Bot className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">{t("aiAssistant")}</span>
            </button>
            <button
              type="button"
              onClick={() => setActiveSheet(null)}
              className="p-2 rounded-xl text-slate-500 hover:text-slate-900 hover:bg-slate-200/70 transition-colors"
              title="Close sheet"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {activeSheet === "quality" && (
            <>
              <DataQualityCard quality={profile.quality} />
              <QualityWarningsBanner warnings={profile.quality.warnings} />
            </>
          )}
          {activeSheet === "columns" && (
            <ColumnOverviewTable columns={profile.columns} />
          )}
          {activeSheet === "numeric" && (
            <NumericStatsTable statistics={profile.statistics} />
          )}
          {activeSheet === "categorical" && (
            <CategoricalDistributionCard categoricalSummary={profile.categorical_summary} />
          )}
          {activeSheet === "dates" && (
            profile.date_summary && profile.date_summary.length > 0 ? (
              <DateSummaryCard dateSummary={profile.date_summary} />
            ) : (
              <div className="bg-slate-50 rounded-2xl border border-slate-200 p-8 text-center text-xs text-slate-500">
                No date/time columns detected in this dataset.
              </div>
            )
          )}
        </div>
      </PopoutSheetModal>
    </div>
  );
}

export default DatasetProfilePage;
