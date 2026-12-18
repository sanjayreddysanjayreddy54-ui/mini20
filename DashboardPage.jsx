import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ChevronRight,
  Database,
  LayoutDashboard,
  LogOut,
  Moon,
  Sparkles,
  Sun,
  User,
} from "lucide-react";
import { useAuth } from "./AuthContext";
import { useLanguage } from "./LanguageContext";
import { useTheme } from "./ThemeContext";
import { useAssistant } from "./AssistantContext";
import { getDatasets } from "./datasetService";
import { PROJECT_TASKS, resolveTaskPath } from "./projectTasks";
import BackButton from "./BackButton";

export function DashboardPage() {
  const { user, isAuthenticated, logout } = useAuth();
  const { t, tf } = useLanguage();
  const { isDark, toggleTheme } = useTheme();
  const { openAssistant } = useAssistant();
  const [datasets, setDatasets] = useState([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState("");
  const [datasetsLoaded, setDatasetsLoaded] = useState(false);

  useEffect(() => {
    let active = true;
    getDatasets()
      .then((list) => {
        if (!active) return;
        const items = Array.isArray(list) ? list : [];
        setDatasets(items);
        if (items.length > 0) {
          setSelectedDatasetId(String(items[0].id));
        }
      })
      .catch(() => {
        if (!active) return;
        setDatasets([]);
      })
      .finally(() => {
        if (active) setDatasetsLoaded(true);
      });
    return () => {
      active = false;
    };
  }, []);

  const activeDatasetId = selectedDatasetId || null;

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <BackButton fallback="/datasets" />
      </div>
      <div className="flex flex-col lg:flex-row gap-6 items-start">
      {/* Left Side Full Topic & Menu Display */}
      <aside className="w-full lg:w-[320px] xl:w-[350px] shrink-0 lg:sticky lg:top-6 bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-200 bg-slate-50 flex items-center justify-between gap-2.5">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="w-8 h-8 rounded-xl bg-brand-600 text-white flex items-center justify-center shadow-sm shrink-0">
              <Sparkles className="w-4 h-4" />
            </div>
            <div className="min-w-0">
              <h2 className="text-xs font-bold text-slate-900 truncate">
                {t("menuTitle")}
              </h2>
              <p className="text-[11px] text-slate-500 truncate">
                {t("menuSubtitle")}
              </p>
            </div>
          </div>
          <span className="px-2 py-0.5 rounded-full bg-brand-50 text-brand-700 border border-brand-200 text-[10px] font-bold shrink-0">
            {tf("topicsCount", { count: PROJECT_TASKS.length })}
          </span>
        </div>

        {/* Active Dataset Target Selector for Dataset-Specific Topics */}
        {datasetsLoaded && datasets.length > 0 && (
          <div className="px-4 py-2.5 border-b border-slate-100 bg-slate-50/70">
            <label
              htmlFor="dashboard-topic-dataset"
              className="block text-[10px] font-semibold uppercase tracking-wider text-slate-500 mb-1"
            >
              {t("targetDatasetTopics")}
            </label>
            <select
              id="dashboard-topic-dataset"
              value={selectedDatasetId}
              onChange={(e) => setSelectedDatasetId(e.target.value)}
              className="w-full px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white text-xs font-semibold text-slate-800 focus:outline-none focus:ring-2 focus:ring-brand-500"
            >
              {datasets.map((ds) => (
                <option key={ds.id} value={String(ds.id)}>
                  {ds.original_filename || ds.filename} ({tf("rowsCountLabel", { count: ds.row_count })})
                </option>
              ))}
            </select>
          </div>
        )}

        {/* Full List of All Project Topics */}
        <div className="p-3 space-y-1.5">
          {PROJECT_TASKS.map((task, idx) => {
            const Icon = task.icon;
            const targetPath = resolveTaskPath(task, isAuthenticated, activeDatasetId);

            if (task.key === "assistant") {
              return (
                <button
                  key={task.key}
                  type="button"
                  onClick={() => openAssistant({ datasetId: activeDatasetId, tab: "chat", side: "right" })}
                  className="w-full text-left flex items-center justify-between gap-2.5 px-3 py-2 rounded-xl border border-slate-200 bg-slate-50/70 hover:border-brand-400 hover:bg-white hover:shadow-sm transition-all group"
                >
                  <div className="flex items-start gap-2.5 min-w-0">
                    <div className={`w-7 h-7 rounded-lg border flex items-center justify-center shrink-0 mt-0.5 ${task.color}`}>
                      <Icon className="w-3.5 h-3.5" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-1.5 flex-wrap">
                        <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-slate-200/70 text-slate-600 leading-none">
                          {String(idx + 1).padStart(2, "0")}
                        </span>
                        <h3 className="text-xs font-bold text-slate-900 group-hover:text-brand-600 leading-tight">
                          {t(task.titleKey || task.title)}
                        </h3>
                      </div>
                      <p className="text-[11px] text-slate-500 mt-0.5 leading-snug">
                        {t(task.descKey || task.description)}
                      </p>
                    </div>
                  </div>
                  <ChevronRight className="w-3.5 h-3.5 text-slate-400 group-hover:text-brand-600 shrink-0 transition-transform group-hover:translate-x-0.5" />
                </button>
              );
            }

            return (
              <Link
                key={task.key}
                to={targetPath}
                className="flex items-center justify-between gap-2.5 px-3 py-2 rounded-xl border border-slate-200 bg-slate-50/70 hover:border-brand-400 hover:bg-white hover:shadow-sm transition-all group"
              >
                <div className="flex items-start gap-2.5 min-w-0">
                  <div className={`w-7 h-7 rounded-lg border flex items-center justify-center shrink-0 mt-0.5 ${task.color}`}>
                    <Icon className="w-3.5 h-3.5" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-1.5 flex-wrap">
                      <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-slate-200/70 text-slate-600 leading-none">
                        {String(idx + 1).padStart(2, "0")}
                      </span>
                      <h3 className="text-xs font-bold text-slate-900 group-hover:text-brand-600 leading-tight">
                        {t(task.titleKey || task.title)}
                      </h3>
                    </div>
                    <p className="text-[11px] text-slate-500 mt-0.5 leading-snug">
                      {t(task.descKey || task.description)}
                    </p>
                  </div>
                </div>
                <ChevronRight className="w-3.5 h-3.5 text-slate-400 group-hover:text-brand-600 shrink-0 transition-transform group-hover:translate-x-0.5" />
              </Link>
            );
          })}
        </div>

        {/* Left Menu Footer */}
        <div className="px-4 py-2.5 border-t border-slate-200 bg-slate-50 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-1.5">
            <Link
              to="/dashboard"
              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-white border border-slate-200 text-[11px] font-semibold text-slate-700 hover:bg-slate-100 transition-colors"
            >
              <LayoutDashboard className="w-3 h-3" />
              {t("home")}
            </Link>
            <button
              type="button"
              onClick={logout}
              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-white border border-slate-200 text-[11px] font-semibold text-rose-600 hover:bg-rose-50 transition-colors"
            >
              <LogOut className="w-3 h-3" />
              {t("signOut")}
            </button>
          </div>

          <button
            type="button"
            onClick={toggleTheme}
            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-brand-600 hover:bg-brand-700 text-white text-[11px] font-semibold shadow-sm transition-colors"
          >
            {isDark ? <Sun className="w-3 h-3" /> : <Moon className="w-3 h-3" />}
            {isDark ? t("light") : t("dark")}
          </button>
        </div>
      </aside>

      {/* Right Side Main Dashboard Content */}
      <div className="flex-1 min-w-0 w-full space-y-6">
        {/* Welcome Banner */}
        <div className="bg-white rounded-2xl border border-slate-200 p-8 shadow-sm">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div>
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-50 text-emerald-700 text-xs font-semibold mb-3 border border-emerald-200">
                <span className="w-2 h-2 rounded-full bg-emerald-500"></span>
                {t("sessionActive")}
              </div>
              <h2 className="text-3xl font-extrabold text-slate-900 tracking-tight">
                {t("welcomeBack")}, {user?.name}!
              </h2>
              <p className="mt-2 text-sm text-slate-600">
                {t("dashboardSubtitle")}
              </p>
            </div>

            <div className="flex items-center gap-3 shrink-0">
              <Link
                to="/datasets"
                className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-semibold text-sm shadow-md shadow-brand-500/20 transition-all"
              >
                <Database className="w-4 h-4" />
                {t("manageDatasets")}
              </Link>
              <button
                onClick={logout}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-700 font-semibold text-sm shadow-sm transition-all"
              >
                <LogOut className="w-4 h-4 text-slate-500" />
                {t("signOut")}
              </button>
            </div>
          </div>
        </div>

        {/* User Profile Card */}
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
          <div className="flex items-center gap-2 font-semibold text-slate-900 pb-3 border-b border-slate-100">
            <User className="w-5 h-5 text-brand-600" />
            {t("userProfileInfo")}
          </div>

          <div className="space-y-3 text-sm">
            <div className="flex justify-between items-center py-1">
              <span className="text-slate-500">{t("fullName")}</span>
              <span className="font-semibold text-slate-800">{user?.name}</span>
            </div>
            <div className="flex justify-between items-center py-1 border-t border-slate-100">
              <span className="text-slate-500">{t("emailAddress")}</span>
              <span className="font-mono text-slate-800">{user?.email}</span>
            </div>
            <div className="flex justify-between items-center py-1 border-t border-slate-100">
              <span className="text-slate-500">{t("userAccountId")}</span>
              <span className="font-mono text-slate-800">#{user?.id}</span>
            </div>
            <div className="flex justify-between items-center py-1 border-t border-slate-100">
              <span className="text-slate-500">{t("accountCreated")}</span>
              <span className="text-slate-800">
                {user?.created_at ? new Date(user.created_at).toLocaleDateString() : t("activeStatus")}
              </span>
            </div>
          </div>
        </div>

        {/* Quick Workspace Overview Card */}
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h3 className="text-sm font-bold text-slate-900">
              {t("yourDatasets")}
            </h3>
            <p className="text-xs text-slate-500 mt-1">
              {!datasetsLoaded
                ? t("checkingDatasets")
                : datasets.length > 0
                ? tf("datasetsAvailableMsg", { count: datasets.length })
                : t("noDatasetsDashboardMsg")}
            </p>
          </div>
          <Link
            to={activeDatasetId ? `/datasets/${activeDatasetId}/dashboard` : "/datasets"}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-brand-200 bg-brand-50 hover:bg-brand-100 text-brand-700 font-semibold text-xs shrink-0 transition-colors"
          >
            <Database className="w-3.5 h-3.5" />
            {activeDatasetId ? t("biDashboardBtn") : t("uploadDataset")}
          </Link>
        </div>
      </div>
    </div>
    </div>
  );
}

export default DashboardPage;
