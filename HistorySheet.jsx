import React, { useMemo, useState } from "react";
import {
  Bot,
  Clock,
  Database,
  History,
  MessageSquare,
  Search,
  Trash2,
  X,
} from "lucide-react";
import { useAssistant } from "./AssistantContext";
import { useAuth } from "./AuthContext";
import { useLanguage } from "./LanguageContext";
import PopoutSheetModal from "./PopoutSheetModal";

export function HistorySheet({ isOpen, onClose }) {
  const { isAuthenticated } = useAuth();
  const { t } = useLanguage();
  const {
    historyItems,
    historyLoading,
    openHistoryEntry,
    removeHistoryEntry,
    clearAllHistory,
    refreshHistory,
  } = useAssistant();
  const [filterText, setFilterText] = useState("");

  const filtered = useMemo(() => {
    const q = filterText.trim().toLowerCase();
    if (!q) return historyItems;
    return historyItems.filter((item) => {
      const hay = `${item.question || ""} ${item.answer || ""} ${item.dataset_name || ""}`.toLowerCase();
      return hay.includes(q);
    });
  }, [filterText, historyItems]);

  return (
    <PopoutSheetModal isOpen={isOpen} onClose={onClose} maxWidth="max-w-3xl">
      <div className="flex flex-col flex-1 min-h-0">
        {/* Header */}
        <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between gap-3 bg-slate-50/80">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-brand-600 text-white flex items-center justify-center shadow-sm">
              <History className="w-4 h-4" />
            </div>
            <div>
              <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                {t("history")}
                <span className="px-2 py-0.5 text-[10px] font-bold rounded-full bg-brand-50 text-brand-700 border border-brand-200">
                  {historyItems.length} saved
                </span>
              </h2>
              <p className="text-[11px] text-slate-500">
                Click any saved search or AI question below to reopen its details immediately
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="p-2 rounded-xl text-slate-500 hover:text-slate-900 hover:bg-slate-200/70 transition-colors"
            title="Close history"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Search & Actions */}
        {isAuthenticated && (
          <div className="px-6 py-3 border-b border-slate-100 bg-white flex flex-wrap items-center justify-between gap-3">
            <div className="relative flex-1 min-w-[200px]">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={filterText}
                onChange={(e) => setFilterText(e.target.value)}
                placeholder="Search saved queries, answers, or dataset..."
                className="w-full pl-8 pr-3 py-1.5 text-xs rounded-lg border border-slate-200 bg-slate-50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-brand-500/20"
              />
            </div>

            <div className="flex items-center gap-3 text-xs">
              <button
                type="button"
                onClick={() => refreshHistory()}
                className="font-semibold text-brand-600 hover:text-brand-700"
              >
                {t("refresh")}
              </button>
              {historyItems.length > 0 && (
                <button
                  type="button"
                  onClick={() => clearAllHistory()}
                  className="inline-flex items-center gap-1 font-semibold text-slate-500 hover:text-rose-600"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  Clear all
                </button>
              )}
            </div>
          </div>
        )}

        {/* Saved Items List */}
        <div className="flex-1 overflow-y-auto p-5 space-y-3">
          {!isAuthenticated ? (
            <div className="py-12 text-center space-y-2">
              <History className="w-8 h-8 text-slate-300 mx-auto" />
              <p className="text-sm font-semibold text-slate-700">Sign in to view your saved history</p>
              <p className="text-xs text-slate-400">
                Your searched questions and AI dataset insights are automatically saved per account.
              </p>
            </div>
          ) : historyLoading && historyItems.length === 0 ? (
            <div className="py-12 text-center space-y-2">
              <div className="w-6 h-6 border-2 border-brand-600 border-t-transparent rounded-full animate-spin mx-auto" />
              <p className="text-xs text-slate-500">Loading saved history...</p>
            </div>
          ) : filtered.length === 0 ? (
            <div className="py-12 text-center space-y-2">
              <History className="w-8 h-8 text-slate-300 mx-auto" />
              <p className="text-sm font-semibold text-slate-700">
                {filterText ? "No matching history items found" : "No search history yet"}
              </p>
              <p className="text-xs text-slate-400">
                Ask questions in the AI Assistant or search dataset rows to save entries here automatically.
              </p>
            </div>
          ) : (
            filtered.map((item) => {
              const isTableSearch = item.entry_type === "dataset_search";
              return (
                <div
                  key={item.id}
                  onClick={() => openHistoryEntry(item)}
                  className="p-4 rounded-xl border border-slate-200 bg-slate-50/70 hover:border-brand-400 hover:bg-white hover:shadow-md transition-all cursor-pointer group"
                >
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex items-start gap-3 min-w-0 flex-1">
                      <div
                        className={`w-8 h-8 rounded-lg border flex items-center justify-center shrink-0 mt-0.5 ${
                          isTableSearch
                            ? "bg-blue-50 text-blue-600 border-blue-200"
                            : "bg-indigo-50 text-indigo-600 border-indigo-200"
                        }`}
                      >
                        {isTableSearch ? (
                          <Database className="w-4 h-4" />
                        ) : (
                          <Bot className="w-4 h-4" />
                        )}
                      </div>

                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-2 mb-1">
                          <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-white border border-slate-200 text-slate-600">
                            {item.dataset_name}
                          </span>
                          <span className="text-[10px] font-semibold text-brand-600">
                            {isTableSearch ? "Dataset Search" : "AI Assistant"}
                          </span>
                        </div>

                        <h4 className="text-xs font-bold text-slate-900 group-hover:text-brand-600 flex items-center gap-1.5">
                          <MessageSquare className="w-3 h-3 shrink-0 text-slate-400" />
                          <span className="truncate">{item.question}</span>
                        </h4>

                        <p className="text-[11px] text-slate-600 mt-1 line-clamp-2 leading-relaxed whitespace-pre-line">
                          {item.answer}
                        </p>

                        <p className="text-[10px] text-slate-400 mt-1.5 flex items-center gap-1">
                          <Clock className="w-3 h-3" />
                          {new Date(item.created_at).toLocaleString()}
                        </p>
                      </div>
                    </div>

                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        removeHistoryEntry(item.id);
                      }}
                      title="Delete history item"
                      className="p-1.5 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 shrink-0 transition-colors"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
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

export default HistorySheet;
