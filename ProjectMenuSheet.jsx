import React from "react";
import { Link, useLocation } from "react-router-dom";
import {
  ChevronRight,
  LayoutDashboard,
  LogOut,
  Moon,
  Sparkles,
  Sun,
  X,
} from "lucide-react";
import { useTheme } from "./ThemeContext";
import { useAuth } from "./AuthContext";
import { useLanguage } from "./LanguageContext";
import { useAssistant } from "./AssistantContext";
import { PROJECT_TASKS, resolveTaskPath } from "./projectTasks";
import PopoutSheetModal from "./PopoutSheetModal";

export function ProjectMenuSheet({ isOpen, onClose }) {
  const { isDark, toggleTheme } = useTheme();
  const { isAuthenticated, logout } = useAuth();
  const { t } = useLanguage();
  const { openAssistant } = useAssistant();
  const location = useLocation();

  const datasetMatch = location.pathname.match(/\/datasets\/(\d+)/);
  const currentDatasetId = datasetMatch ? datasetMatch[1] : null;

  return (
    <PopoutSheetModal
      isOpen={isOpen}
      onClose={onClose}
      datasetId={currentDatasetId}
      maxWidth="max-w-3xl"
    >
      <div className="flex flex-col flex-1 min-h-0">
        {/* Header */}
        <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between bg-slate-50/80">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-brand-600 text-white flex items-center justify-center shadow-sm">
              <Sparkles className="w-4 h-4" />
            </div>
            <div>
              <h2 className="text-sm font-bold text-slate-900">{t("menuTitle")}</h2>
              <p className="text-[11px] text-slate-500">
                {t("menuSubtitle")}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-2 rounded-xl text-slate-500 hover:text-slate-900 hover:bg-slate-200/70 transition-colors"
            title="Close menu"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Task List Popout Cards */}
        <div className="flex-1 overflow-y-auto p-6 grid grid-cols-1 sm:grid-cols-2 gap-3.5">
          {PROJECT_TASKS.map((task) => {
            const Icon = task.icon;
            const targetPath = resolveTaskPath(task, isAuthenticated, currentDatasetId);

            if (task.key === "assistant") {
              return (
                <button
                  key={task.key}
                  type="button"
                  onClick={() => {
                    onClose();
                    openAssistant({ datasetId: currentDatasetId, tab: "chat" });
                  }}
                  className="text-left flex items-center justify-between gap-3 p-4 rounded-xl border border-slate-200 bg-slate-50/70 hover:border-brand-400 hover:shadow-md transition-all group"
                >
                  <div className="flex items-start gap-3 min-w-0">
                    <div className={`w-9 h-9 rounded-xl border flex items-center justify-center shrink-0 ${task.color}`}>
                      <Icon className="w-4 h-4" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <h3 className="text-xs font-bold text-slate-900 group-hover:text-brand-600 truncate">
                        {t(task.titleKey || task.title)}
                      </h3>
                      <p className="text-[11px] text-slate-500 mt-1 leading-relaxed line-clamp-2">
                        {t(task.descKey || task.description)}
                      </p>
                    </div>
                  </div>
                  <ChevronRight className="w-4 h-4 text-slate-400 group-hover:text-brand-600 shrink-0 transition-transform group-hover:translate-x-0.5" />
                </button>
              );
            }

            return (
              <Link
                key={task.key}
                to={targetPath}
                onClick={onClose}
                className="flex items-center justify-between gap-3 p-4 rounded-xl border border-slate-200 bg-slate-50/70 hover:border-brand-400 hover:shadow-md transition-all group"
              >
                <div className="flex items-start gap-3 min-w-0">
                  <div className={`w-9 h-9 rounded-xl border flex items-center justify-center shrink-0 ${task.color}`}>
                    <Icon className="w-4 h-4" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <h3 className="text-xs font-bold text-slate-900 group-hover:text-brand-600 truncate">
                      {t(task.titleKey || task.title)}
                    </h3>
                    <p className="text-[11px] text-slate-500 mt-1 leading-relaxed line-clamp-2">
                      {t(task.descKey || task.description)}
                    </p>
                  </div>
                </div>
                <ChevronRight className="w-4 h-4 text-slate-400 group-hover:text-brand-600 shrink-0 transition-transform group-hover:translate-x-0.5" />
              </Link>
            );
          })}
        </div>

        {/* Footer: Quick Links & Brightness Mode */}
        <div className="px-6 py-4 border-t border-slate-200 bg-slate-50 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Link
              to={isAuthenticated ? "/dashboard" : "/"}
              onClick={onClose}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white border border-slate-200 text-xs font-semibold text-slate-700 hover:bg-slate-100 transition-colors"
            >
              <LayoutDashboard className="w-3.5 h-3.5" />
              {t("home")}
            </Link>
            <button
              type="button"
              onClick={() => {
                logout();
                onClose();
              }}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white border border-slate-200 text-xs font-semibold text-rose-600 hover:bg-rose-50 transition-colors"
            >
              <LogOut className="w-3.5 h-3.5" />
              {t("signOut")}
            </button>
          </div>

          <button
            type="button"
            onClick={toggleTheme}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold shadow-sm transition-colors"
          >
            {isDark ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />}
            {isDark ? t("light") : t("dark")}
          </button>
        </div>
      </div>
    </PopoutSheetModal>
  );
}

export default ProjectMenuSheet;
