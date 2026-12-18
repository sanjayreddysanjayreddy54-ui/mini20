import React from "react";
import { Hash, Calculator } from "lucide-react";
import { useLanguage } from "./LanguageContext";

export function NumericStatsTable({ statistics }) {
  const { t } = useLanguage();
  if (!statistics || statistics.length === 0) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center text-slate-400 text-xs shadow-sm">
        No numeric columns detected in this dataset.
      </div>
    );
  }

  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden space-y-4">
      <div className="px-6 pt-5 flex items-center justify-between">
        <div>
          <h3 className="font-bold text-slate-900 text-base flex items-center gap-2">
            <Calculator className="w-4 h-4 text-brand-600" />
            {t("numericSummaryTitle")}
          </h3>
          <p className="text-xs text-slate-500 mt-0.5">
            Five-number summary, mean, standard deviation, and interquartile spread.
          </p>
        </div>
        <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-blue-50 text-blue-700 border border-blue-200">
          {statistics.length} Numeric {statistics.length === 1 ? "Column" : "Columns"}
        </span>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs text-slate-600 font-mono">
          <thead className="bg-slate-50 text-[11px] font-bold uppercase tracking-wider text-slate-500 border-y border-slate-200 font-sans">
            <tr>
              <th className="px-6 py-3">Column</th>
              <th className="px-4 py-3 text-right">Count</th>
              <th className="px-4 py-3 text-right">Mean</th>
              <th className="px-4 py-3 text-right">Median</th>
              <th className="px-4 py-3 text-right">Std Dev</th>
              <th className="px-4 py-3 text-right">Min</th>
              <th className="px-4 py-3 text-right">Q1 (25%)</th>
              <th className="px-4 py-3 text-right">Q3 (75%)</th>
              <th className="px-4 py-3 text-right">Max</th>
              <th className="px-4 py-3 text-right">IQR</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {statistics.map((s) => (
              <tr key={s.column} className="hover:bg-slate-50/70 transition-colors">
                <td className="px-6 py-3.5 font-semibold text-slate-900 font-sans flex items-center gap-1.5">
                  <Hash className="w-3.5 h-3.5 text-blue-500" />
                  {s.column}
                </td>
                <td className="px-4 py-3.5 text-right font-medium text-slate-800">
                  {s.count.toLocaleString()}
                </td>
                <td className="px-4 py-3.5 text-right font-bold text-brand-700">
                  {s.mean !== null ? s.mean.toLocaleString() : "-"}
                </td>
                <td className="px-4 py-3.5 text-right font-semibold text-slate-800">
                  {s.median !== null ? s.median.toLocaleString() : "-"}
                </td>
                <td className="px-4 py-3.5 text-right text-slate-500">
                  {s.std !== null ? s.std.toLocaleString() : "-"}
                </td>
                <td className="px-4 py-3.5 text-right text-slate-700">
                  {s.min !== null ? s.min.toLocaleString() : "-"}
                </td>
                <td className="px-4 py-3.5 text-right text-slate-500">
                  {s.q25 !== null ? s.q25.toLocaleString() : "-"}
                </td>
                <td className="px-4 py-3.5 text-right text-slate-500">
                  {s.q75 !== null ? s.q75.toLocaleString() : "-"}
                </td>
                <td className="px-4 py-3.5 text-right text-slate-700">
                  {s.max !== null ? s.max.toLocaleString() : "-"}
                </td>
                <td className="px-4 py-3.5 text-right text-indigo-600 font-semibold">
                  {s.iqr !== null ? s.iqr.toLocaleString() : "-"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default NumericStatsTable;
