import React from "react";
import { Layers, Tag } from "lucide-react";
import { useLanguage } from "./LanguageContext";

export function CategoricalDistributionCard({ categoricalSummary }) {
  const { t } = useLanguage();
  if (!categoricalSummary || categoricalSummary.length === 0) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center text-slate-400 text-xs shadow-sm">
        No categorical columns detected in this dataset.
      </div>
    );
  }

  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-5">
      <div className="flex items-center justify-between pb-3 border-b border-slate-100">
        <div>
          <h3 className="font-bold text-slate-900 text-base flex items-center gap-2">
            <Layers className="w-4 h-4 text-purple-600" />
            {t("categoricalDistTitle")}
          </h3>
          <p className="text-xs text-slate-500 mt-0.5">
            Top frequent categories, distinct cardinality, and percentage shares.
          </p>
        </div>
        <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-purple-50 text-purple-700 border border-purple-200">
          {categoricalSummary.length} Categorical {categoricalSummary.length === 1 ? "Column" : "Columns"}
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {categoricalSummary.map((cat) => (
          <div key={cat.column} className="p-4 rounded-xl border border-slate-100 bg-slate-50/60 space-y-3">
            <div className="flex items-center justify-between">
              <span className="font-bold text-slate-900 text-xs font-mono">{cat.column}</span>
              <span className="text-[10px] font-bold text-slate-500 bg-white px-2 py-0.5 rounded border border-slate-200">
                {cat.unique_count.toLocaleString()} unique
              </span>
            </div>

            <div className="space-y-2">
              {cat.top_values && cat.top_values.length > 0 ? (
                cat.top_values.map((v, i) => (
                  <div key={i} className="space-y-1">
                    <div className="flex justify-between items-center text-xs">
                      <span className="text-slate-700 truncate max-w-[160px] font-medium" title={v.value}>
                        {v.value || <em className="text-slate-400">empty</em>}
                      </span>
                      <span className="font-mono text-slate-500 text-[11px]">
                        {v.count.toLocaleString()} ({v.percentage}%)
                      </span>
                    </div>
                    <div className="w-full bg-slate-200 h-1.5 rounded-full overflow-hidden">
                      <div
                        className="bg-purple-600 h-1.5 rounded-full"
                        style={{ width: `${Math.min(100, v.percentage)}%` }}
                      />
                    </div>
                  </div>
                ))
              ) : (
                <p className="text-xs text-slate-400 italic">No category values found.</p>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default CategoricalDistributionCard;
