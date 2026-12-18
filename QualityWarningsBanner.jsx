import React from "react";
import { AlertTriangle, AlertCircle, Info, CheckCircle2 } from "lucide-react";

export function QualityWarningsBanner({ warnings }) {
  if (!warnings || warnings.length === 0) {
    return (
      <div className="bg-emerald-50 border border-emerald-200 rounded-2xl p-4 flex items-center gap-3 text-emerald-800 text-xs shadow-sm">
        <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0" />
        <span className="font-semibold">
          No data quality warnings detected. Your dataset structure is clean and ready for analytical processing.
        </span>
      </div>
    );
  }

  const severityConfig = {
    critical: {
      bg: "bg-rose-50",
      border: "border-rose-200",
      text: "text-rose-800",
      badge: "bg-rose-100 text-rose-800 border-rose-300",
      icon: <AlertCircle className="w-4 h-4 text-rose-600 shrink-0 mt-0.5" />,
    },
    warning: {
      bg: "bg-amber-50",
      border: "border-amber-200",
      text: "text-amber-800",
      badge: "bg-amber-100 text-amber-800 border-amber-300",
      icon: <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />,
    },
    info: {
      bg: "bg-blue-50",
      border: "border-blue-200",
      text: "text-blue-800",
      badge: "bg-blue-100 text-blue-800 border-blue-300",
      icon: <Info className="w-4 h-4 text-blue-600 shrink-0 mt-0.5" />,
    },
  };

  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-3">
      <div className="flex items-center justify-between pb-2 border-b border-slate-100">
        <h4 className="font-bold text-slate-900 text-sm flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-amber-500" />
          Data Quality Warnings & Advisories ({warnings.length})
        </h4>
        <span className="text-xs text-slate-400">Automated Hygiene Checks</span>
      </div>

      <div className="space-y-2">
        {warnings.map((w, idx) => {
          const cfg = severityConfig[w.severity] || severityConfig.info;
          return (
            <div
              key={idx}
              className={`flex items-start justify-between p-3 rounded-xl border text-xs gap-3 ${cfg.bg} ${cfg.border} ${cfg.text}`}
            >
              <div className="flex items-start gap-2.5">
                {cfg.icon}
                <div>
                  <span className="font-semibold">{w.message}</span>
                  {w.column && (
                    <span className="ml-2 font-mono text-[11px] bg-white/70 px-1.5 py-0.5 rounded border border-slate-200 text-slate-700">
                      column: {w.column}
                    </span>
                  )}
                </div>
              </div>
              <span className={`text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded border ${cfg.badge} shrink-0`}>
                {w.severity}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default QualityWarningsBanner;
