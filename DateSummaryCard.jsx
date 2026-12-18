import React from "react";
import { Calendar, Clock, ArrowRight } from "lucide-react";

export function DateSummaryCard({ dateSummary }) {
  if (!dateSummary || dateSummary.length === 0) {
    return null;
  }

  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
      <div className="flex items-center justify-between pb-3 border-b border-slate-100">
        <div>
          <h3 className="font-bold text-slate-900 text-base flex items-center gap-2">
            <Calendar className="w-4 h-4 text-indigo-600" />
            Detected Date & Time Ranges
          </h3>
          <p className="text-xs text-slate-500 mt-0.5">
            Temporal coverage, earliest date, latest date, and span duration.
          </p>
        </div>
        <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200">
          {dateSummary.length} Date {dateSummary.length === 1 ? "Column" : "Columns"}
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {dateSummary.map((d) => (
          <div key={d.column} className="p-4 rounded-xl border border-indigo-100 bg-indigo-50/40 space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-bold text-slate-900 text-xs font-mono">{d.column}</span>
              {d.date_range_days !== null && (
                <span className="text-[11px] font-bold text-indigo-700 bg-white px-2 py-0.5 rounded border border-indigo-200 flex items-center gap-1">
                  <Clock className="w-3 h-3" />
                  {d.date_range_days.toLocaleString()} Days Span
                </span>
              )}
            </div>

            <div className="flex items-center justify-between text-xs text-slate-700 pt-1">
              <div>
                <span className="text-slate-400 block text-[10px] uppercase font-bold">Start Date</span>
                <span className="font-mono font-bold text-slate-800">{d.min_date || "Unknown"}</span>
              </div>
              <ArrowRight className="w-4 h-4 text-indigo-400" />
              <div className="text-right">
                <span className="text-slate-400 block text-[10px] uppercase font-bold">End Date</span>
                <span className="font-mono font-bold text-slate-800">{d.max_date || "Unknown"}</span>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default DateSummaryCard;
