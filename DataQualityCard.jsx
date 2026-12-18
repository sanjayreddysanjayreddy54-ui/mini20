import React, { useState } from "react";
import { ShieldCheck, ShieldAlert, AlertTriangle, Info, ChevronDown, ChevronUp, CheckCircle2 } from "lucide-react";

export function DataQualityCard({ quality }) {
  const [showDeductions, setShowDeductions] = useState(false);

  if (!quality) return null;

  const {
    score,
    grade,
    color,
    total_cells,
    total_missing_cells,
    overall_missing_percentage,
    duplicate_rows,
    duplicate_percentage,
    deductions,
  } = quality;

  const colorStyles = {
    emerald: {
      bg: "bg-emerald-50",
      border: "border-emerald-200",
      text: "text-emerald-700",
      badge: "bg-emerald-100 text-emerald-800",
      bar: "bg-emerald-500",
      ring: "stroke-emerald-500",
    },
    blue: {
      bg: "bg-blue-50",
      border: "border-blue-200",
      text: "text-blue-700",
      badge: "bg-blue-100 text-blue-800",
      bar: "bg-blue-500",
      ring: "stroke-blue-500",
    },
    amber: {
      bg: "bg-amber-50",
      border: "border-amber-200",
      text: "text-amber-700",
      badge: "bg-amber-100 text-amber-800",
      bar: "bg-amber-500",
      ring: "stroke-amber-500",
    },
    rose: {
      bg: "bg-rose-50",
      border: "border-rose-200",
      text: "text-rose-700",
      badge: "bg-rose-100 text-rose-800",
      bar: "bg-rose-500",
      ring: "stroke-rose-500",
    },
  }[color] || {
    bg: "bg-slate-50",
    border: "border-slate-200",
    text: "text-slate-700",
    badge: "bg-slate-100 text-slate-800",
    bar: "bg-brand-500",
    ring: "stroke-brand-500",
  };

  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-6">
      <div className="flex items-center justify-between pb-3 border-b border-slate-100">
        <div className="flex items-center gap-2">
          <div className={`p-2 rounded-xl ${colorStyles.bg} ${colorStyles.text}`}>
            {score >= 75 ? <ShieldCheck className="w-5 h-5" /> : <ShieldAlert className="w-5 h-5" />}
          </div>
          <div>
            <h3 className="font-bold text-slate-900 text-base">Data Quality Health Score</h3>
            <p className="text-xs text-slate-500">
              Composite hygiene index evaluated across completeness, uniqueness, and consistency.
            </p>
          </div>
        </div>
        <span className={`px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider ${colorStyles.badge}`}>
          {grade} Grade
        </span>
      </div>

      {/* Main Score Visual Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 items-center">
        {/* Score Radial / Badge */}
        <div className="flex flex-col items-center justify-center p-6 bg-slate-50 rounded-2xl border border-slate-100 text-center">
          <div className="relative w-28 h-28 flex items-center justify-center">
            <svg className="w-full h-full transform -rotate-90" viewBox="0 0 100 100">
              <circle
                cx="50"
                cy="50"
                r="40"
                className="stroke-slate-200"
                strokeWidth="10"
                fill="transparent"
              />
              <circle
                cx="50"
                cy="50"
                r="40"
                className={colorStyles.ring}
                strokeWidth="10"
                strokeDasharray={`${2 * Math.PI * 40}`}
                strokeDashoffset={`${2 * Math.PI * 40 * (1 - score / 100)}`}
                strokeLinecap="round"
                fill="transparent"
                style={{ transition: "stroke-dashoffset 0.8s ease-in-out" }}
              />
            </svg>
            <div className="absolute flex flex-col items-center">
              <span className="text-3xl font-black text-slate-900">{score}</span>
              <span className="text-[10px] uppercase font-bold text-slate-400">/ 100</span>
            </div>
          </div>
          <span className="mt-3 text-xs font-semibold text-slate-600">Health Index</span>
        </div>

        {/* Hygiene Breakdown Metrics */}
        <div className="md:col-span-2 grid grid-cols-2 gap-4">
          <div className="p-4 rounded-xl border border-slate-100 bg-slate-50/60 space-y-1">
            <div className="flex justify-between items-center text-xs text-slate-500 font-medium">
              <span>Missing Values</span>
              <span className="font-mono font-bold text-slate-700">{overall_missing_percentage}%</span>
            </div>
            <p className="text-lg font-extrabold text-slate-900">
              {total_missing_cells.toLocaleString()}{" "}
              <span className="text-xs font-normal text-slate-500">/ {total_cells.toLocaleString()} cells</span>
            </p>
            <div className="w-full bg-slate-200 h-1.5 rounded-full overflow-hidden mt-2">
              <div
                className={`h-full ${overall_missing_percentage > 20 ? "bg-rose-500" : "bg-emerald-500"}`}
                style={{ width: `${Math.min(100, overall_missing_percentage)}%` }}
              />
            </div>
          </div>

          <div className="p-4 rounded-xl border border-slate-100 bg-slate-50/60 space-y-1">
            <div className="flex justify-between items-center text-xs text-slate-500 font-medium">
              <span>Duplicate Rows</span>
              <span className="font-mono font-bold text-slate-700">{duplicate_percentage}%</span>
            </div>
            <p className="text-lg font-extrabold text-slate-900">
              {duplicate_rows.toLocaleString()}{" "}
              <span className="text-xs font-normal text-slate-500">duplicate records</span>
            </p>
            <div className="w-full bg-slate-200 h-1.5 rounded-full overflow-hidden mt-2">
              <div
                className={`h-full ${duplicate_rows > 0 ? "bg-amber-500" : "bg-emerald-500"}`}
                style={{ width: `${Math.min(100, duplicate_percentage)}%` }}
              />
            </div>
          </div>
        </div>
      </div>

      {/* Itemized Score Deductions Accordion */}
      <div className="pt-2 border-t border-slate-100">
        <button
          onClick={() => setShowDeductions(!showDeductions)}
          className="w-full flex items-center justify-between text-xs font-semibold text-slate-600 hover:text-slate-900 py-1 transition-colors"
        >
          <span className="flex items-center gap-1.5">
            <Info className="w-3.5 h-3.5 text-brand-600" />
            {deductions && deductions.length > 0
              ? `Score Breakdown (${deductions.length} deduction${deductions.length > 1 ? "s" : ""} applied)`
              : "Score Breakdown (No deductions — Perfect Hygiene)"}
          </span>
          {showDeductions ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
        </button>

        {showDeductions && (
          <div className="mt-3 space-y-2">
            {deductions && deductions.length > 0 ? (
              deductions.map((d, idx) => (
                <div
                  key={idx}
                  className="flex items-start justify-between p-3 rounded-xl bg-slate-50 border border-slate-100 text-xs"
                >
                  <div>
                    <span className="font-bold text-slate-800">{d.category}</span>
                    <p className="text-slate-500 mt-0.5">{d.reason}</p>
                  </div>
                  <span className="font-mono font-bold text-rose-600 whitespace-nowrap ml-4">
                    -{d.points_deducted} pts
                  </span>
                </div>
              ))
            ) : (
              <div className="flex items-center gap-2 p-3 rounded-xl bg-emerald-50 border border-emerald-100 text-emerald-800 text-xs font-medium">
                <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
                Zero data quality deductions! This dataset meets all completeness, uniqueness, and consistency standards.
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

export default DataQualityCard;
