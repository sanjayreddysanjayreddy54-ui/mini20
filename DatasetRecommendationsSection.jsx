import React, { useState } from "react";
import { Lightbulb } from "lucide-react";
import { useLanguage } from "./LanguageContext";
import { formatCurrencyOrNumber } from "./currency";

export function buildRecommendations(analytics, currency = "USD", i18n = null) {
  if (!analytics || !analytics.row_count || analytics.row_count < 1) {
    return [];
  }

  const t = i18n?.t;
  const tf = i18n?.tf;
  const translateKpiLabel = i18n?.translateKpiLabel || ((l) => l);

  const recs = [];
  const missing = analytics.missing_values || {};
  const totalMissing = missing.total_missing_cells || 0;
  const missingPct = missing.overall_missing_percentage || 0;
  const duplicateRows = analytics.duplicate_rows || 0;
  const catInfo = analytics.categorical_information || [];
  const numericStats = analytics.numeric_statistics || [];
  const kpis = analytics.kpis || [];

  // 1. Data-quality improvement actions
  if (totalMissing > 0) {
    const byCol = missing.by_column || {};
    const worstCols = Object.entries(byCol)
      .filter(([, cnt]) => cnt > 0)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 2)
      .map(([col]) => `'${col}'`)
      .join(" and ");

    const colsPart = worstCols
      ? tf
        ? tf("recStartingWith", { cols: worstCols })
        : `, starting with ${worstCols}`
      : "";

    recs.push({
      tag: t ? t("tagDataQuality") : "Data Quality",
      tone: "amber",
      title: t ? t("recMissingTitle") : "Address Missing Values",
      detail: tf
        ? tf("recMissingDetail", {
            total: totalMissing.toLocaleString(),
            pct: missingPct,
            cols: colsPart,
          })
        : `Review and clean ${totalMissing.toLocaleString()} missing cells (${missingPct}% of data)${colsPart} to improve reporting accuracy.`,
    });
  }

  if (duplicateRows > 0) {
    recs.push({
      tag: t ? t("tagDataHygiene") : "Data Hygiene",
      tone: "rose",
      title: t ? t("recDuplicateTitle") : "Remove Duplicate Records",
      detail: tf
        ? tf("recDuplicateDetail", {
            count: duplicateRows.toLocaleString(),
            pct: analytics.duplicate_percentage || 0,
          })
        : `Deduplicate ${duplicateRows.toLocaleString()} repeated rows (${
            analytics.duplicate_percentage || 0
          }%) so aggregated totals and averages are not inflated.`,
    });
  }

  // 2. High / low performing categories
  for (const cat of catInfo.slice(0, 2)) {
    const vals = cat.top_values || [];
    if (vals.length >= 2) {
      const top = vals[0];
      const low = vals[vals.length - 1];
      recs.push({
        tag: t ? t("tagPerformanceFocus") : "Performance Focus",
        tone: "emerald",
        title: tf ? tf("recCategoryTitle", { col: cat.column }) : `Prioritize & Rebalance '${cat.column}'`,
        detail: tf
          ? tf("recCategoryDetail", {
              top: top.value,
              topPct: top.percentage,
              low: low.value,
              lowPct: low.percentage,
            })
          : `'${top.value}' leads (${top.percentage}% share) while '${low.value}' trails (${low.percentage}%). Focus resources on top performers and investigate growth barriers in lower-performing segments.`,
      });
    }
  }

  // 3. Numeric spread / attention area
  const highSpread = numericStats.find(
    (s) => s.mean !== null && s.std !== null && s.mean > 0 && s.std > s.mean * 0.75
  );
  if (highSpread) {
    recs.push({
      tag: t ? t("tagVarianceAlert") : "Variance Alert",
      tone: "blue",
      title: tf ? tf("recSpreadTitle", { col: highSpread.column }) : `Investigate Spread in '${highSpread.column}'`,
      detail: tf
        ? tf("recSpreadDetail", {
            col: highSpread.column,
            min: highSpread.min,
            max: highSpread.max,
          })
        : `'${highSpread.column}' shows wide variation (min: ${highSpread.min}, max: ${highSpread.max}). Segmenting high- and low-value records can uncover key drivers.`,
    });
  }

  // 4. KPI-driven decision support
  if (kpis.length > 0 && recs.length < 4) {
    const topKpi = kpis.find((k) => k.kpi_type === "numeric") || kpis[0];
    const kpiLabel = translateKpiLabel(topKpi.label);
    const kpiVal = formatCurrencyOrNumber(topKpi.value, topKpi, currency);
    recs.push({
      tag: t ? t("tagKpiAction") : "KPI Action",
      tone: "indigo",
      title: tf ? tf("recKpiTitle", { label: kpiLabel }) : `Track '${kpiLabel}' Trends`,
      detail: tf
        ? tf("recKpiDetail", { label: kpiLabel, val: kpiVal })
        : `Use '${kpiLabel}' (${kpiVal}) as a primary benchmark and monitor how top categories or regions contribute to it over time.`,
    });
  }

  return recs;
}

const TONE_CLASSES = {
  amber: "bg-amber-50 text-amber-700 border-amber-200",
  rose: "bg-rose-50 text-rose-700 border-rose-200",
  emerald: "bg-emerald-50 text-emerald-700 border-emerald-200",
  blue: "bg-blue-50 text-blue-700 border-blue-200",
  indigo: "bg-indigo-50 text-indigo-700 border-indigo-200",
};

export function DatasetRecommendationsSection({ analytics, currency = "USD" }) {
  const { t, tf, translateKpiLabel } = useLanguage();
  const [selectedRec, setSelectedRec] = useState("all");
  const recommendations = buildRecommendations(analytics, currency, {
    t,
    tf,
    translateKpiLabel,
  });

  const visibleRecommendations =
    selectedRec === "all"
      ? recommendations
      : recommendations.filter((_, idx) => String(idx) === selectedRec);

  return (
    <section className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-slate-100">
        <div>
          <h3 className="text-base font-bold text-slate-900 flex items-center gap-2">
            <Lightbulb className="w-4 h-4 text-amber-500" />
            {t("recommendations")}
          </h3>
          <p className="text-xs text-slate-500 mt-0.5">
            {t("recommendationsSubtitle")}
          </p>
        </div>

        {recommendations.length > 0 && (
          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Choose recommendation"
              value={selectedRec}
              onChange={(e) => setSelectedRec(e.target.value)}
              className="px-3 py-1.5 rounded-xl border border-slate-200 bg-slate-50 text-xs font-semibold text-slate-700 focus:outline-none cursor-pointer"
            >
              <option value="all">{t("allLabel")} ({recommendations.length})</option>
              {recommendations.map((rec, idx) => (
                <option key={idx} value={String(idx)}>
                  {rec.title}
                </option>
              ))}
            </select>
            <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-amber-50 text-amber-700 border border-amber-200">
              {tf("recommendationsCountBadge", { count: visibleRecommendations.length })}
            </span>
          </div>
        )}
      </div>

      {recommendations.length === 0 ? (
        <p className="text-xs text-slate-500 py-2">{t("notEnoughRecs")}</p>
      ) : (
        <div className="rounded-xl border border-slate-200/80 bg-slate-50/60 divide-y divide-slate-200/70">
          {visibleRecommendations.map((rec, idx) => (
            <div key={idx} className="p-4 space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <h4 className="text-sm font-bold text-slate-900">{rec.title}</h4>
                <span
                  className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded border shrink-0 ${
                    TONE_CLASSES[rec.tone] || TONE_CLASSES.indigo
                  }`}
                >
                  {rec.tag}
                </span>
              </div>
              <p className="text-xs text-slate-600 leading-relaxed">{rec.detail}</p>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}

export default DatasetRecommendationsSection;
