import React from "react";
import {
  AlertCircle,
  Bell,
  Bot,
  CheckCheck,
  CheckCircle2,
  Flame,
  Info,
  RefreshCw,
  Trash2,
  TrendingUp,
  X,
} from "lucide-react";
import { useNotifications } from "./NotificationContext";
import { useLanguage } from "./LanguageContext";
import { useAssistant } from "./AssistantContext";
import PopoutSheetModal from "./PopoutSheetModal";

function getTypeStyle(item) {
  if (item.kind === "trending_item") {
    return {
      icon: Flame,
      cls: "bg-orange-50 text-orange-600 border-orange-200",
    };
  }
  if (item.kind === "trending_sale") {
    return {
      icon: TrendingUp,
      cls: "bg-emerald-50 text-emerald-600 border-emerald-200",
    };
  }
  switch (item.type) {
    case "success":
      return {
        icon: CheckCircle2,
        cls: "bg-emerald-50 text-emerald-600 border-emerald-200",
      };
    case "warning":
    case "error":
      return {
        icon: AlertCircle,
        cls: "bg-amber-50 text-amber-600 border-amber-200",
      };
    case "info":
    default:
      return {
        icon: Info,
        cls: "bg-brand-50 text-brand-600 border-brand-200",
      };
  }
}

export function NotificationsSheet({ isOpen, onClose }) {
  const {
    notifications,
    unreadCount,
    trendingLoading,
    refreshTrendingNotifications,
    markAsRead,
    markAllAsRead,
    clearNotifications,
  } = useNotifications();
  const { t } = useLanguage();
  const { openAssistant } = useAssistant();

  return (
    <PopoutSheetModal isOpen={isOpen} onClose={onClose} maxWidth="max-w-2xl">
      <div className="flex flex-col flex-1 min-h-0">
        {/* Header */}
        <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between gap-3 bg-slate-50/80">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-brand-600 text-white flex items-center justify-center shadow-sm">
              <Bell className="w-4 h-4" />
            </div>
            <div>
              <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                {t("notifications")}
                {unreadCount > 0 && (
                  <span className="px-2 py-0.5 text-[10px] font-bold rounded-full bg-rose-500 text-white">
                    {unreadCount} new
                  </span>
                )}
              </h2>
              <p className="text-[11px] text-slate-500">
                Trending items, sales highlights, uploads, and BI updates from your datasets
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="p-2 rounded-xl text-slate-500 hover:text-slate-900 hover:bg-slate-200/70 transition-colors"
            title="Close notifications"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Actions Bar */}
        <div className="px-6 py-2.5 border-b border-slate-100 flex items-center justify-between text-xs bg-white gap-2">
          <button
            type="button"
            onClick={refreshTrendingNotifications}
            disabled={trendingLoading}
            className="inline-flex items-center gap-1.5 font-semibold text-slate-600 hover:text-brand-600 disabled:opacity-40"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${trendingLoading ? "animate-spin" : ""}`} />
            Refresh Trends
          </button>
          <div className="flex items-center gap-3">
            {notifications.length > 0 && (
              <>
                <button
                  type="button"
                  onClick={markAllAsRead}
                  disabled={unreadCount === 0}
                  className="inline-flex items-center gap-1.5 font-semibold text-brand-600 hover:text-brand-700 disabled:opacity-40"
                >
                  <CheckCheck className="w-3.5 h-3.5" />
                  Mark all as read
                </button>
                <button
                  type="button"
                  onClick={clearNotifications}
                  className="inline-flex items-center gap-1.5 font-semibold text-slate-500 hover:text-rose-600"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  Clear all
                </button>
              </>
            )}
          </div>
        </div>

        {/* List */}
        <div className="flex-1 overflow-y-auto p-5 space-y-3">
          {notifications.length === 0 ? (
            <div className="py-12 text-center space-y-2">
              <Bell className="w-8 h-8 text-slate-300 mx-auto" />
              <p className="text-sm font-semibold text-slate-700">No notifications yet</p>
              <p className="text-xs text-slate-400">
                Trending item &amp; sales alerts from your uploaded datasets will appear here.
              </p>
            </div>
          ) : (
            notifications.map((item) => {
              const meta = getTypeStyle(item);
              const Icon = meta.icon;
              return (
                <div
                  key={item.id}
                  onClick={() => !item.read && markAsRead(item.id)}
                  className={`p-4 rounded-xl border transition-all flex items-start gap-3 cursor-pointer ${
                    item.read
                      ? "bg-slate-50/60 border-slate-200/70"
                      : "bg-brand-50/40 border-brand-200 shadow-sm"
                  }`}
                >
                  <div className={`w-8 h-8 rounded-lg border flex items-center justify-center shrink-0 ${meta.cls}`}>
                    <Icon className="w-4 h-4" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between gap-2">
                      <h4 className="text-xs font-bold text-slate-900 truncate">
                        {item.title}
                      </h4>
                      {!item.read && (
                        <span className="w-2 h-2 rounded-full bg-brand-600 shrink-0" title="Unread" />
                      )}
                    </div>
                    <p className="text-xs text-slate-600 mt-1 leading-relaxed">
                      {item.message}
                    </p>
                    <div className="flex flex-wrap items-center justify-between gap-2 mt-2">
                      <p className="text-[10px] text-slate-400">
                        {new Date(item.createdAt).toLocaleString()}
                      </p>
                      {item.datasetId && (
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            if (!item.read) markAsRead(item.id);
                            openAssistant({ datasetId: item.datasetId, tab: "chat", side: "right" });
                          }}
                          className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-white border border-slate-200 hover:border-brand-300 text-[10px] font-semibold text-brand-600 transition-colors"
                        >
                          <Bot className="w-3 h-3" />
                          Ask AI
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              );
            })
          )}
        </div>
      </div>
    </PopoutSheetModal>
  );
}

export default NotificationsSheet;
