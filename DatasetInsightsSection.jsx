import React from "react";
import { Sparkles } from "lucide-react";
import { useLanguage } from "./LanguageContext";
import { formatCurrencyOrNumber } from "./currency";

function formatVal(val) {
  if (typeof val === "number") {
    return val.toLocaleString(undefined, { maximumFractionDigits: 2 });
  }
  return String(val);
}

export function buildInsights(analytics, currency = "USD", i18n = null) {
  if (!analytics || !analytics.row_count || analytics.row_count < 1) {
    return [];
  }

  const tf = i18n?.tf;
  const translateKpiLabel = i18n?.translateKpiLabel || ((l) => l);

  const insights = [];
  const kpis = analytics.kpis || [];
  const numericStats = analytics.numeric_statistics || [];
  const catInfo = analytics.categorical_information || [];
  const missing = analytics.missing_values || {};
  const totalMissing = missing.total_missing_cells || 0;
  const missingPct = missing.overall_missing_percentage || 0;
  const duplicateRows = analytics.duplicate_rows || 0;

  // 1. Key KPI highlights
  if (kpis.length > 0) {
    const numericKpis = kpis.filter((k) => k.kpi_type !== "categorical").slice(0, 3);
    if (numericKpis.length > 0) {
      const summary = numericKpis
        .map((k) => `${translateKpiLabel(k.label)}: ${formatCurrencyOrNumber(k.value, k, currency)}`)
        .join(" | ");
      insights.push(
        tf ? tf("insightKpiMetrics", { summary }) : `Key performance metrics — ${summary}.`
      );
    }
  }

  // 2. Highest / lowest values from numeric columns
  const rangedNumerics = numericStats.filter(
    (s) => s.min !== null && s.max !== null && s.min !== s.max
  );
  for (const stat of rangedNumerics.slice(0, 2)) {
    insights.push(
      tf
        ? tf("insightNumericRange", {
            col: stat.column,
            min: formatVal(stat.min),
            max: formatVal(stat.max),
            mean: formatVal(stat.mean),
          })
        : `Column '${stat.column}' spans from a low of ${formatVal(stat.min)} to a high of ${formatVal(stat.max)} (mean: ${formatVal(stat.mean)}).`
    );
  }

  // 3. Category or region concentration patterns
  for (const cat of catInfo.slice(0, 2)) {
    const top = cat.top_values && cat.top_values[0];
    if (top) {
      insights.push(
        tf
          ? tf("insightTopCategory", {
              col: cat.column,
              val: top.value,
              pct: top.percentage,
              count: top.count.toLocaleString(),
            })
          : `In '${cat.column}', '${top.value}' is the most common value, accounting for ${top.percentage}% (${top.count.toLocaleString()} records).`
      );
    }
  }

  // 4. Missing-data & duplicate warnings
  if (totalMissing > 0) {
    const byCol = missing.by_column || {};
    const topMissing = Object.entries(byCol)
      .filter(([, cnt]) => cnt > 0)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 2)
      .map(([col, cnt]) => `'${col}' (${cnt})`)
      .join(", ");
    const colsSuffix = topMissing
      ? tf
        ? tf("insightHighestIn", { cols: topMissing })
        : `, highest in ${topMissing}`
      : "";
    insights.push(
      tf
        ? tf("insightMissingWarn", {
            total: totalMissing.toLocaleString(),
            pct: missingPct,
            cols: colsSuffix,
          })
        : `Missing-data warning: ${totalMissing.toLocaleString()} missing values (${missingPct}% of cells)${colsSuffix}.`
    );
  }

  if (duplicateRows > 0) {
    insights.push(
      tf
        ? tf("insightDuplicateNotice", {
            count: duplicateRows.toLocaleString(),
            pct: analytics.duplicate_percentage || 0,
          })
        : `Data hygiene notice: ${duplicateRows.toLocaleString()} duplicate rows (${analytics.duplicate_percentage || 0}%) detected.`
    );
  }

  return insights;
}

export function DatasetInsightsSection({ analytics, currency = "USD" }) {
  const { t, tf, translateKpiLabel } = useLanguage();
  const insights = buildInsights(analytics, currency, { tf, translateKpiLabel });

  return (
    <section className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
      <div className="flex items-center justify-between pb-3 border-b border-slate-100">
        <div>
          <h3 className="text-base font-bold text-slate-900 flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-brand-600" />
            {t("aiInsights")}
          </h3>
          <p className="text-xs text-slate-500 mt-0.5">
            {t("insightsSubtitle")}
          </p>
        </div>
        {insights.length > 0 && (
          <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-brand-50 text-brand-700 border border-brand-200">
            {tf("insightsCountBadge", { count: insights.length })}
          </span>
        )}
      </div>

      {insights.length === 0 ? (
        <p className="text-xs text-slate-500 py-2">{t("notEnoughInsights")}</p>
      ) : (
        <ul className="space-y-2.5 list-disc pl-5 text-xs sm:text-sm text-slate-700">
          {insights.map((text, idx) => (
            <li key={idx} className="leading-relaxed">
              {text}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export default DatasetInsightsSection;
