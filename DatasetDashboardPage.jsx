import React, { useState, useEffect, useCallback } from "react";
import { useParams, Link, useSearchParams } from "react-router-dom";
import {
  ArrowLeft,
  Activity,
  AlertCircle,
  AlertTriangle,
  BarChart3,
  Bot,
  ChevronRight,
  Clock,
  Copy,
  Database,
  FileSpreadsheet,
  FileText,
  Layers,
  Lightbulb,
  RefreshCw,
  Sparkles,
  Table2,
  TrendingUp,
  X,
} from "lucide-react";
import { analyzeDataset, getDatasetPreview } from "./datasetService";
import RecommendedChartCard from "./RecommendedChartCard";
import DatasetInsightsSection from "./DatasetInsightsSection";
import DatasetRecommendationsSection from "./DatasetRecommendationsSection";
import DatasetReportSection from "./DatasetReportSection";
import { useLanguage } from "./LanguageContext";
import { useNotifications } from "./NotificationContext";
import { useAssistant } from "./AssistantContext";
import { formatCurrencyOrNumber } from "./currency";
import BackButton from "./BackButton";
import PopoutSheetModal from "./PopoutSheetModal";

export function DatasetDashboardPage() {
  const { id } = useParams();
  const [searchParams, setSearchParams] = useSearchParams();
  const { t, tf, translateKpiLabel, translateKpiType } = useLanguage();
  const { addNotification } = useNotifications();
  const { openAssistant, currency, setCurrency } = useAssistant();
  const [analytics, setAnalytics] = useState(null);
  const [previewRows, setPreviewRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState(null);
  const [selectedChartType, setSelectedChartType] = useState("all");
  const [activeSheet, setActiveSheet] = useState(null); // "kpis" | "charts" | "insights" | "recommendations" | "reports" | null

  useEffect(() => {
    const sheetParam = searchParams.get("sheet");
    const assistParam = searchParams.get("assistant");
    if (sheetParam && ["kpis", "charts", "insights", "recommendations", "reports"].includes(sheetParam)) {
      setActiveSheet(sheetParam);
    }
    if (assistParam === "1") {
      openAssistant({ datasetId: id, tab: "chat", side: "right" });
      const nextParams = new URLSearchParams(searchParams);
      nextParams.delete("assistant");
      setSearchParams(nextParams, { replace: true });
    }
  }, [id, openAssistant, searchParams, setSearchParams]);

  const handleCurrencyChange = (next) => {
    setCurrency(next);
  };

  const loadAnalytics = useCallback(
    async (isRefresh = false) => {
      if (isRefresh) setRefreshing(true);
      else setLoading(true);
      setError(null);

      try {
        const [analyticsRes, previewRes] = await Promise.allSettled([
          analyzeDataset(id),
          getDatasetPreview(id),
        ]);

        if (analyticsRes.status === "rejected") {
          throw analyticsRes.reason;
        }

        setAnalytics(analyticsRes.value);
        if (isRefresh && analyticsRes.value?.filename) {
          addNotification({
            title: "BI Analysis Refreshed",
            message: `Updated KPIs and charts for '${analyticsRes.value.filename}'.`,
            type: "info",
          });
        }
        if (previewRes.status === "fulfilled" && previewRes.value?.first_10_rows) {
          setPreviewRows(previewRes.value.first_10_rows);
        } else {
          setPreviewRows([]);
        }
      } catch (err) {
        setError(
          err?.response?.data?.detail ||
            "Failed to load dataset analytics. Please check that the dataset exists and try again."
        );
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    [id, addNotification]
  );

  useEffect(() => {
    loadAnalytics(false);
  }, [loadAnalytics]);

  if (loading) {
    return (
      <div className="min-h-[60vh] flex flex-col items-center justify-center space-y-3">
        <div className="w-8 h-8 border-2 border-brand-600 border-t-transparent rounded-full animate-spin" />
        <p className="text-sm font-semibold text-slate-700">{t("analyzingDashboard")}</p>
        <p className="text-xs text-slate-400">{t("computingMetrics")}</p>
      </div>
    );
  }

  if (error || !analytics) {
    return (
      <div className="max-w-2xl mx-auto py-12 space-y-4 text-center">
        <div className="w-12 h-12 rounded-2xl bg-rose-50 text-rose-600 flex items-center justify-center mx-auto mb-2">
          <AlertCircle className="w-6 h-6" />
        </div>
        <h3 className="text-lg font-bold text-slate-900">{t("dashboardError")}</h3>
        <p className="text-sm text-slate-600 max-w-md mx-auto">
          {error || t("analyticsLoadFailed")}
        </p>
        <div className="flex items-center justify-center gap-3 pt-2">
          <button
            onClick={() => loadAnalytics(false)}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-brand-600 text-white text-xs font-semibold hover:bg-brand-700 transition-colors shadow-sm"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            {t("retry")}
          </button>
          <BackButton fallback="/dashboard" />
        </div>
      </div>
    );
  }

  const kpis = analytics.kpis || [];
  const chartRecommendations = analytics.chart_recommendations || [];
  const filteredCharts =
    selectedChartType === "all"
      ? chartRecommendations
      : chartRecommendations.filter(
          (rec) => (rec.chart_type || "").toLowerCase() === selectedChartType
        );

  const dashboardModules = [
    {
      key: "kpis",
      title: t("kpis"),
      subtitle: tf("kpisDetectedSub", { count: kpis.length }),
      icon: TrendingUp,
      color: "text-brand-600 bg-brand-50 border-brand-200",
    },
    {
      key: "charts",
      title: t("charts"),
      subtitle: tf("chartOptionsSub", { count: chartRecommendations.length }),
      icon: BarChart3,
      color: "text-indigo-600 bg-indigo-50 border-indigo-200",
    },
    {
      key: "insights",
      title: t("aiInsights"),
      subtitle: t("insightsSub"),
      icon: Sparkles,
      color: "text-purple-600 bg-purple-50 border-purple-200",
    },
    {
      key: "recommendations",
      title: t("recommendations"),
      subtitle: t("recommendationsSub"),
      icon: Lightbulb,
      color: "text-amber-600 bg-amber-50 border-amber-200",
    },
    {
      key: "reports",
      title: t("reports"),
      subtitle: t("reportsSub"),
      icon: FileText,
      color: "text-emerald-600 bg-emerald-50 border-emerald-200",
    },
  ];

  const activeModule = dashboardModules.find((m) => m.key === activeSheet);

  return (
    <div className="max-w-7xl mx-auto space-y-8 pb-12">
      {/* Header Bar */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 pb-4 border-b border-slate-200">
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-2.5">
            <BackButton fallback="/dashboard" />
            <span className="text-xs font-bold uppercase tracking-wider text-brand-600">
              {t("biDashboard")}
            </span>
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-xl sm:text-2xl font-bold text-slate-900 tracking-tight flex items-center gap-2 break-all">
                <FileSpreadsheet className="w-6 h-6 text-brand-600 shrink-0" />
                {analytics.filename}
              </h2>
              <span
                className={`inline-flex px-2 py-0.5 rounded text-[11px] font-bold uppercase tracking-wide border ${
                  analytics.file_type === "csv"
                    ? "bg-amber-50 text-amber-700 border-amber-200"
                    : "bg-emerald-50 text-emerald-700 border-emerald-200"
                }`}
              >
                {analytics.file_type}
              </span>
            </div>
            <div className="flex flex-wrap items-center gap-3 text-xs text-slate-500 mt-1">
              <span>{t("automatedOverview")}</span>
              <span>&bull;</span>
              <span className="flex items-center gap-1 text-slate-400">
                <Clock className="w-3 h-3" />
                {tf("analyzedAt", { time: new Date(analytics.analyzed_at).toLocaleTimeString() })}
              </span>
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {/* Dollars ($) & Rupees (₹) Switch Button */}
          <div
            className="inline-flex items-center rounded-xl border border-slate-200 bg-white p-1 shadow-sm"
            role="group"
            aria-label="Currency switch"
          >
            <button
              type="button"
              onClick={() => handleCurrencyChange("USD")}
              className={`px-2.5 py-1 rounded-lg text-xs font-bold transition-colors ${
                currency === "USD"
                  ? "bg-brand-600 text-white shadow-sm"
                  : "text-slate-600 hover:text-slate-900"
              }`}
              title="Display amounts in US Dollars ($)"
            >
              $ USD
            </button>
            <button
              type="button"
              onClick={() => handleCurrencyChange("INR")}
              className={`px-2.5 py-1 rounded-lg text-xs font-bold transition-colors ${
                currency === "INR"
                  ? "bg-brand-600 text-white shadow-sm"
                  : "text-slate-600 hover:text-slate-900"
              }`}
              title="Display amounts in Indian Rupees (₹)"
            >
              ₹ INR
            </button>
          </div>

          <Link
            to={`/datasets/${id}/view`}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold rounded-xl text-emerald-700 bg-emerald-50 hover:bg-emerald-100 border border-emerald-200 shadow-sm transition-colors"
          >
            <Table2 className="w-3.5 h-3.5 text-emerald-600" />
            {t("viewDatasetTitle")}
          </Link>

          <Link
            to={`/datasets/${id}/profile`}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold rounded-xl text-slate-700 bg-white hover:bg-slate-50 border border-slate-200 shadow-sm transition-colors"
          >
            <Activity className="w-3.5 h-3.5 text-slate-500" />
            {t("datasetProfile")}
          </Link>

          {/* Attractive AI Dataset Assistant Button with Logo */}
          <button
            type="button"
            onClick={() => openAssistant({ datasetId: id, tab: "chat", side: "right" })}
            className="inline-flex items-center gap-2 px-3.5 py-2 text-xs font-semibold rounded-xl text-white bg-gradient-to-r from-indigo-600 via-brand-600 to-purple-600 hover:opacity-95 shadow-md shadow-brand-500/25 transition-all"
          >
            <span className="relative flex items-center justify-center w-5 h-5 rounded-lg bg-white/20">
              <Bot className="w-3.5 h-3.5 text-white" />
              <Sparkles className="w-2.5 h-2.5 text-amber-300 absolute -top-1 -right-1" />
            </span>
            {t("aiAssistant")}
          </button>

          <button
            onClick={() => loadAnalytics(true)}
            disabled={refreshing}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold rounded-xl text-white bg-brand-600 hover:bg-brand-700 shadow-sm transition-colors disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${refreshing ? "animate-spin" : ""}`} />
            {refreshing ? t("refreshing") : t("refresh")}
          </button>
        </div>
      </div>

      {/* Dataset Summary */}
      <section className="space-y-4">
        <div>
          <h3 className="text-base font-bold text-slate-900 flex items-center gap-2">
            <Database className="w-4 h-4 text-brand-600" />
            {t("datasetSummary")}
          </h3>
          <p className="text-xs text-slate-500 mt-0.5">
            {t("datasetSummarySubtitle")}
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-1">
            <div className="flex items-center justify-between text-xs font-semibold text-slate-500 uppercase tracking-wider">
              <span>{t("totalRows")}</span>
              <Database className="w-4 h-4 text-brand-600" />
            </div>
            <p className="text-2xl font-black text-slate-900">
              {analytics.row_count.toLocaleString()}
            </p>
            <span className="text-[11px] text-slate-400">{t("recordsAnalyzed")}</span>
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-1">
            <div className="flex items-center justify-between text-xs font-semibold text-slate-500 uppercase tracking-wider">
              <span>{t("totalColumns")}</span>
              <Layers className="w-4 h-4 text-purple-600" />
            </div>
            <p className="text-2xl font-black text-slate-900">
              {analytics.column_count.toLocaleString()}
            </p>
            <span className="text-[11px] text-slate-400">{t("attributesDetected")}</span>
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-1">
            <div className="flex items-center justify-between text-xs font-semibold text-slate-500 uppercase tracking-wider">
              <span>{t("missingValues")}</span>
              <AlertTriangle
                className={`w-4 h-4 ${
                  analytics.missing_values?.total_missing_cells > 0
                    ? "text-amber-500"
                    : "text-emerald-500"
                }`}
              />
            </div>
            <p className="text-2xl font-black text-slate-900">
              {(analytics.missing_values?.total_missing_cells ?? 0).toLocaleString()}
            </p>
            <span className="text-[11px] text-slate-500">
              {tf("percentOfCells", { pct: analytics.missing_values?.overall_missing_percentage ?? 0 })}
            </span>
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-1">
            <div className="flex items-center justify-between text-xs font-semibold text-slate-500 uppercase tracking-wider">
              <span>{t("duplicateRows")}</span>
              <Copy
                className={`w-4 h-4 ${
                  analytics.duplicate_rows > 0 ? "text-rose-500" : "text-emerald-500"
                }`}
              />
            </div>
            <p className="text-2xl font-black text-slate-900">
              {(analytics.duplicate_rows ?? 0).toLocaleString()}
            </p>
            <span className="text-[11px] text-slate-500">
              {tf("percentOfRows", { pct: analytics.duplicate_percentage ?? 0 })}
            </span>
          </div>
        </div>
      </section>

      {/* Separate BI Sheet Selector List */}
      <section className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-base font-bold text-slate-900">
              {t("biAnalysisSheets")}
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              {t("biAnalysisSheetsSubtitle")}
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {dashboardModules.map((mod) => {
            const Icon = mod.icon;
            return (
              <button
                key={mod.key}
                type="button"
                onClick={() => setActiveSheet(mod.key)}
                className="text-left bg-white rounded-2xl border border-slate-200 p-5 shadow-sm hover:border-brand-400 hover:shadow-md transition-all flex items-center justify-between gap-3 group"
              >
                <div className="flex items-center gap-3.5 min-w-0">
                  <div className={`w-11 h-11 rounded-xl border flex items-center justify-center shrink-0 ${mod.color}`}>
                    <Icon className="w-5 h-5" />
                  </div>
                  <div className="min-w-0">
                    <h4 className="text-sm font-bold text-slate-900 group-hover:text-brand-600 truncate">
                      {mod.title}
                    </h4>
                    <p className="text-xs text-slate-500 truncate mt-0.5">
                      {mod.subtitle}
                    </p>
                  </div>
                </div>
                <ChevronRight className="w-4 h-4 text-slate-400 group-hover:text-brand-600 shrink-0 transition-transform group-hover:translate-x-0.5" />
              </button>
            );
          })}

          {/* AI Dataset Assistant Card with Attractive Logo */}
          <button
            type="button"
            onClick={() => openAssistant({ datasetId: id, tab: "chat", side: "right" })}
            className="text-left bg-gradient-to-br from-indigo-50 via-white to-purple-50 rounded-2xl border border-indigo-200 p-5 shadow-sm hover:border-brand-500 hover:shadow-md transition-all flex items-center justify-between gap-3 group"
          >
            <div className="flex items-center gap-3.5 min-w-0">
              <div className="relative w-11 h-11 rounded-2xl bg-gradient-to-br from-indigo-600 via-brand-600 to-purple-600 text-white flex items-center justify-center shrink-0 shadow-md shadow-brand-500/25">
                <Bot className="w-5 h-5" />
                <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-amber-400 text-slate-900 flex items-center justify-center shadow">
                  <Sparkles className="w-2.5 h-2.5" />
                </span>
              </div>
              <div className="min-w-0">
                <h4 className="text-sm font-bold text-slate-900 group-hover:text-brand-600 truncate">
                  {t("aiAssistant")}
                </h4>
                <p className="text-xs text-slate-500 truncate mt-0.5">
                  {t("chatWithGeminiSub")}
                </p>
              </div>
            </div>
            <ChevronRight className="w-4 h-4 text-indigo-500 group-hover:text-brand-600 shrink-0 transition-transform group-hover:translate-x-0.5" />
          </button>
        </div>
      </section>

      {/* Popout Sheet Modal docked on Left Side beside Right-Side AI Assistant */}
      <PopoutSheetModal
        isOpen={Boolean(activeSheet && activeModule)}
        onClose={() => {
          setActiveSheet(null);
          setSearchParams({});
        }}
        datasetId={id}
        maxWidth="max-w-5xl"
      >
        {activeModule && (
          <>
            {/* Popout Sheet Header */}
            <div className="px-6 py-4 border-b border-slate-200 flex flex-wrap items-center justify-between gap-3 bg-slate-50/80">
              <div className="flex items-center gap-3">
                <div className={`w-9 h-9 rounded-xl border flex items-center justify-center ${activeModule.color}`}>
                  <activeModule.icon className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-base font-bold text-slate-900">{activeModule.title}</h3>
                  <p className="text-xs text-slate-500">{analytics.filename}</p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <div
                  className="inline-flex items-center rounded-xl border border-slate-200 bg-white p-1 shadow-sm"
                  role="group"
                  aria-label="Currency switch in popout"
                >
                  <button
                    type="button"
                    onClick={() => handleCurrencyChange("USD")}
                    className={`px-2 py-1 rounded-lg text-[11px] font-bold transition-colors ${
                      currency === "USD"
                        ? "bg-brand-600 text-white shadow-sm"
                        : "text-slate-600 hover:text-slate-900"
                    }`}
                  >
                    $ USD
                  </button>
                  <button
                    type="button"
                    onClick={() => handleCurrencyChange("INR")}
                    className={`px-2 py-1 rounded-lg text-[11px] font-bold transition-colors ${
                      currency === "INR"
                        ? "bg-brand-600 text-white shadow-sm"
                        : "text-slate-600 hover:text-slate-900"
                    }`}
                  >
                    ₹ INR
                  </button>
                </div>
                <button
                  type="button"
                  onClick={() => openAssistant({ datasetId: id, tab: "chat", side: "right" })}
                  className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl bg-brand-50 hover:bg-brand-100 text-brand-700 border border-brand-200 text-xs font-semibold transition-colors"
                  title="Ask AI Assistant about this sheet"
                >
                  <Bot className="w-3.5 h-3.5" />
                  <span className="hidden sm:inline">{t("aiAssistant")}</span>
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setActiveSheet(null);
                    setSearchParams({});
                  }}
                  className="p-2 rounded-xl text-slate-500 hover:text-slate-900 hover:bg-slate-200/70 transition-colors"
                  title="Close sheet"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            </div>

            {/* Popout Sheet Body (renders ONLY the selected option) */}
            <div className="flex-1 overflow-y-auto p-6">
              {activeSheet === "kpis" && (
                <div className="space-y-4">
                  {kpis.length === 0 ? (
                    <div className="bg-slate-50 rounded-2xl border border-slate-200 p-8 text-center text-xs text-slate-500">
                      {t("noKpisDetected")}
                    </div>
                  ) : (
                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                      {kpis.map((kpi) => (
                        <div
                          key={kpi.key}
                          className="bg-slate-50/70 rounded-2xl border border-slate-200 p-5 shadow-sm flex flex-col justify-between space-y-3"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
                              {translateKpiLabel(kpi.label)}
                            </span>
                            <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded bg-white text-slate-600 border border-slate-200">
                              {translateKpiType(kpi.kpi_type)}
                            </span>
                          </div>
                          <p className="text-2xl font-black text-slate-900 truncate" title={String(kpi.value)}>
                            {formatCurrencyOrNumber(kpi.value, kpi, currency)}
                          </p>
                          <div className="text-[11px] text-slate-400 font-mono truncate">
                            {t("sourceLabel")}: {kpi.source_column}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {activeSheet === "charts" && (
                <div className="space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-slate-100">
                    <div className="inline-flex items-center gap-2 bg-slate-50 border border-slate-200 rounded-xl px-3 py-1.5">
                      <span className="text-xs font-semibold text-slate-500">{t("selectChartType")}:</span>
                      <select
                        aria-label="Choose chart type"
                        value={selectedChartType}
                        onChange={(e) => setSelectedChartType(e.target.value)}
                        className="bg-transparent text-xs font-bold text-slate-800 focus:outline-none cursor-pointer"
                      >
                        <option value="all">{t("allCharts")} ({chartRecommendations.length})</option>
                        <option value="line">{t("lineChart")}</option>
                        <option value="bar">{t("barChart")}</option>
                        <option value="scatter">{t("scatterChart")}</option>
                        <option value="pie">{t("pieChart")}</option>
                        <option value="histogram">{t("histogramChart")}</option>
                      </select>
                    </div>
                    <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200">
                      {tf("chartsCountBadge", { count: filteredCharts.length })}
                    </span>
                  </div>

                  {filteredCharts.length === 0 ? (
                    <div className="bg-slate-50 rounded-2xl border border-slate-200 p-8 text-center text-xs text-slate-500">
                      {t("noSuitableChart")}
                    </div>
                  ) : (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      {filteredCharts.map((rec, index) => (
                        <RecommendedChartCard
                          key={`${rec.chart_type}-${rec.x_column}-${rec.y_column || "none"}-${index}`}
                          recommendation={rec}
                          analytics={analytics}
                          previewRows={previewRows}
                          currency={currency}
                        />
                      ))}
                    </div>
                  )}
                </div>
              )}

              {activeSheet === "insights" && (
                <DatasetInsightsSection analytics={analytics} currency={currency} />
              )}

              {activeSheet === "recommendations" && (
                <DatasetRecommendationsSection analytics={analytics} currency={currency} />
              )}

              {activeSheet === "reports" && (
                <DatasetReportSection analytics={analytics} currency={currency} />
              )}
            </div>
          </>
        )}
      </PopoutSheetModal>

      {/* Global AI Assistant renders in MainLayout so state stays seamless */}
    </div>
  );
}

export default DatasetDashboardPage;
