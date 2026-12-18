import React, { useState } from "react";
import { BarChart3, LineChart, PieChart, ScatterChart } from "lucide-react";
import { convertCurrencyValue, isMonetaryName } from "./currency";
import { useLanguage } from "./LanguageContext";

const COLORS = ["#4f46e5", "#0ea5e9", "#10b981", "#f59e0b", "#ec4899", "#8b5cf6"];

function getChartBadge(chartType, t) {
  switch ((chartType || "").toLowerCase()) {
    case "line":
      return { icon: LineChart, badge: "bg-blue-50 text-blue-700 border-blue-200", label: t ? t("lineChart") : "Line Chart" };
    case "bar":
      return { icon: BarChart3, badge: "bg-indigo-50 text-indigo-700 border-indigo-200", label: t ? t("barChart") : "Bar Chart" };
    case "pie":
      return { icon: PieChart, badge: "bg-purple-50 text-purple-700 border-purple-200", label: t ? t("pieChart") : "Pie Chart" };
    case "scatter":
      return { icon: ScatterChart, badge: "bg-emerald-50 text-emerald-700 border-emerald-200", label: t ? t("scatterChart") : "Scatter Chart" };
    case "histogram":
    default:
      return { icon: BarChart3, badge: "bg-amber-50 text-amber-700 border-amber-200", label: t ? t("histogramChart") : "Histogram" };
  }
}

function formatNum(val) {
  if (val === null || val === undefined || Number.isNaN(val)) return "-";
  if (Math.abs(val) >= 1000) return Math.round(val).toLocaleString();
  return Number(val.toFixed(2)).toString();
}

function polarToCartesian(cx, cy, r, angleDeg) {
  const rad = ((angleDeg - 90) * Math.PI) / 180.0;
  return { x: cx + r * Math.cos(rad), y: cy + r * Math.sin(rad) };
}

function describeArc(cx, cy, r, startAngle, endAngle) {
  const start = polarToCartesian(cx, cy, r, endAngle);
  const end = polarToCartesian(cx, cy, r, startAngle);
  const largeArcFlag = endAngle - startAngle <= 180 ? "0" : "1";
  return `M ${cx} ${cy} L ${start.x} ${start.y} A ${r} ${r} 0 ${largeArcFlag} 0 ${end.x} ${end.y} Z`;
}

export function RecommendedChartCard({ recommendation, analytics, previewRows = [], currency = "USD" }) {
  const { t } = useLanguage();
  const [hoveredIndex, setHoveredIndex] = useState(null);
  const { chart_type, title, x_column, y_column } = recommendation;
  const type = (chart_type || "").toLowerCase();
  const meta = getChartBadge(type, t);
  const ChartIcon = meta.icon;
  const isMonetaryY = isMonetaryName(y_column || x_column);
  const formatChartVal = (v) => {
    if (v === null || v === undefined || Number.isNaN(v)) return "-";
    if (!isMonetaryY) return formatNum(v);
    const val = convertCurrencyValue(v, currency);
    return currency === "INR" ? `₹${formatNum(val)}` : `$${formatNum(val)}`;
  };

  const catInfo = (analytics?.categorical_information || []).find((c) => c.column === x_column);

  const renderPie = () => {
    const items = catInfo?.top_values || [];
    if (items.length === 0) return null;
    const total = items.reduce((acc, item) => acc + item.count, 0);
    if (total === 0) return null;

    let currentAngle = 0;
    const slices = items.map((item, i) => {
      const sliceAngle = (item.count / total) * 360;
      const start = currentAngle;
      const end = currentAngle + (sliceAngle >= 360 ? 359.99 : sliceAngle);
      currentAngle += sliceAngle;
      return {
        ...item,
        color: COLORS[i % COLORS.length],
        path: describeArc(70, 70, 58, start, end),
      };
    });

    return (
      <div className="flex flex-col sm:flex-row items-center gap-5 pt-2">
        <svg viewBox="0 0 140 140" className="w-36 h-36 shrink-0">
          {slices.map((s, i) => (
            <path
              key={i}
              d={s.path}
              fill={s.color}
              stroke="#ffffff"
              strokeWidth="1.5"
              className="transition-opacity cursor-pointer"
              opacity={hoveredIndex === null || hoveredIndex === i ? 1 : 0.45}
              onMouseEnter={() => setHoveredIndex(i)}
              onMouseLeave={() => setHoveredIndex(null)}
            >
              <title>{`${s.value}: ${s.count} (${s.percentage}%)`}</title>
            </path>
          ))}
          <circle cx="70" cy="70" r="24" fill="#ffffff" />
        </svg>

        <div className="flex-1 w-full space-y-1.5">
          {slices.map((s, i) => (
            <div
              key={i}
              onMouseEnter={() => setHoveredIndex(i)}
              onMouseLeave={() => setHoveredIndex(null)}
              className={`flex items-center justify-between text-xs px-2 py-1 rounded-lg transition-colors cursor-pointer ${
                hoveredIndex === i ? "bg-slate-100" : ""
              }`}
            >
              <div className="flex items-center gap-2 min-w-0">
                <span className="w-2.5 h-2.5 rounded-full shrink-0" style={{ backgroundColor: s.color }} />
                <span className="text-slate-700 font-medium truncate">{s.value}</span>
              </div>
              <span className="font-mono text-slate-500 text-[11px] shrink-0 ml-2">
                {s.count.toLocaleString()} ({s.percentage}%)
              </span>
            </div>
          ))}
        </div>
      </div>
    );
  };

  const renderBar = () => {
    let bars = [];
    if (y_column && previewRows.length > 0) {
      const grouped = new Map();
      for (const row of previewRows) {
        const key = row[x_column];
        const val = Number(row[y_column]);
        if (key !== null && key !== undefined && !Number.isNaN(val)) {
          const k = String(key);
          grouped.set(k, (grouped.get(k) || 0) + val);
        }
      }
      bars = Array.from(grouped.entries())
        .map(([label, value]) => ({ label, value }))
        .sort((a, b) => b.value - a.value)
        .slice(0, 6);
    }

    if (bars.length === 0 && catInfo?.top_values?.length > 0) {
      bars = catInfo.top_values.map((v) => ({ label: v.value, value: v.count }));
    }

    if (bars.length === 0) return null;
    const maxVal = Math.max(...bars.map((b) => Math.abs(b.value)), 1);

    return (
      <div className="pt-2">
        <svg viewBox="0 0 360 165" className="w-full h-44 overflow-visible">
          {bars.map((bar, i) => {
            const slotW = 320 / bars.length;
            const barW = Math.min(36, slotW * 0.6);
            const x = 30 + i * slotW + (slotW - barW) / 2;
            const h = Math.max(4, (Math.abs(bar.value) / maxVal) * 110);
            const y = 128 - h;
            const isHovered = hoveredIndex === i;

            return (
              <g
                key={i}
                onMouseEnter={() => setHoveredIndex(i)}
                onMouseLeave={() => setHoveredIndex(null)}
                className="cursor-pointer"
              >
                <rect
                  x={x}
                  y={y}
                  width={barW}
                  height={h}
                  rx="4"
                  fill={isHovered ? "#4338ca" : "#4f46e5"}
                />
                <text
                  x={x + barW / 2}
                  y={y - 5}
                  textAnchor="middle"
                  className="fill-slate-600 text-[9px] font-mono font-semibold"
                >
                  {formatChartVal(bar.value)}
                </text>
                <text
                  x={x + barW / 2}
                  y={146}
                  textAnchor="middle"
                  className="fill-slate-500 text-[9px]"
                >
                  {bar.label.length > 10 ? `${bar.label.slice(0, 9)}…` : bar.label}
                </text>
                <title>{`${bar.label}: ${formatChartVal(bar.value)}`}</title>
              </g>
            );
          })}
          <line x1="24" y1="128" x2="352" y2="128" stroke="#e2e8f0" strokeWidth="1" />
        </svg>
      </div>
    );
  };

  const renderLine = () => {
    const points = previewRows
      .filter((r) => r[x_column] != null && r[y_column] != null && !Number.isNaN(Number(r[y_column])))
      .map((r) => ({ xLabel: String(r[x_column]), yVal: Number(r[y_column]) }))
      .sort((a, b) => a.xLabel.localeCompare(b.xLabel));

    if (points.length < 2) return null;

    const minY = Math.min(...points.map((p) => p.yVal));
    const maxY = Math.max(...points.map((p) => p.yVal));
    const rangeY = maxY - minY || 1;

    const coords = points.map((p, i) => {
      const x = 36 + (i / (points.length - 1)) * 304;
      const y = 122 - ((p.yVal - minY) / rangeY) * 96;
      return { ...p, x, y };
    });

    const polylinePoints = coords.map((c) => `${c.x},${c.y}`).join(" ");

    return (
      <div className="pt-2">
        <svg viewBox="0 0 360 160" className="w-full h-44">
          <line x1="36" y1="26" x2="340" y2="26" stroke="#f1f5f9" strokeWidth="1" />
          <line x1="36" y1="74" x2="340" y2="74" stroke="#f1f5f9" strokeWidth="1" />
          <line x1="36" y1="122" x2="340" y2="122" stroke="#e2e8f0" strokeWidth="1" />

          <text x="30" y="29" textAnchor="end" className="fill-slate-400 text-[9px] font-mono">
            {formatChartVal(maxY)}
          </text>
          <text x="30" y="125" textAnchor="end" className="fill-slate-400 text-[9px] font-mono">
            {formatChartVal(minY)}
          </text>

          <polyline
            fill="none"
            stroke="#2563eb"
            strokeWidth="2.5"
            strokeLinejoin="round"
            strokeLinecap="round"
            points={polylinePoints}
          />

          {coords.map((c, i) => (
            <g
              key={i}
              onMouseEnter={() => setHoveredIndex(i)}
              onMouseLeave={() => setHoveredIndex(null)}
              className="cursor-pointer"
            >
              <circle
                cx={c.x}
                cy={c.y}
                r={hoveredIndex === i ? 5.5 : 3.5}
                fill="#2563eb"
                stroke="#ffffff"
                strokeWidth="1.5"
              />
              {hoveredIndex === i && (
                <text
                  x={c.x}
                  y={c.y - 10}
                  textAnchor="middle"
                  className="fill-slate-800 text-[10px] font-mono font-bold"
                >
                  {formatChartVal(c.yVal)}
                </text>
              )}
              <title>{`${c.xLabel}: ${formatChartVal(c.yVal)}`}</title>
            </g>
          ))}

          <text x="36" y="142" textAnchor="start" className="fill-slate-500 text-[9px]">
            {coords[0].xLabel.slice(0, 12)}
          </text>
          <text x="340" y="142" textAnchor="end" className="fill-slate-500 text-[9px]">
            {coords[coords.length - 1].xLabel.slice(0, 12)}
          </text>
        </svg>
      </div>
    );
  };

  const renderScatter = () => {
    const pts = previewRows
      .filter(
        (r) =>
          r[x_column] != null &&
          r[y_column] != null &&
          !Number.isNaN(Number(r[x_column])) &&
          !Number.isNaN(Number(r[y_column]))
      )
      .map((r) => ({ xVal: Number(r[x_column]), yVal: Number(r[y_column]) }));

    if (pts.length < 2) return null;

    const minX = Math.min(...pts.map((p) => p.xVal));
    const maxX = Math.max(...pts.map((p) => p.xVal));
    const minY = Math.min(...pts.map((p) => p.yVal));
    const maxY = Math.max(...pts.map((p) => p.yVal));
    const rangeX = maxX - minX || 1;
    const rangeY = maxY - minY || 1;

    return (
      <div className="pt-2">
        <svg viewBox="0 0 360 160" className="w-full h-44">
          <line x1="36" y1="20" x2="36" y2="126" stroke="#e2e8f0" strokeWidth="1" />
          <line x1="36" y1="126" x2="340" y2="126" stroke="#e2e8f0" strokeWidth="1" />

          <text x="30" y="25" textAnchor="end" className="fill-slate-400 text-[9px] font-mono">
            {formatNum(maxY)}
          </text>
          <text x="30" y="126" textAnchor="end" className="fill-slate-400 text-[9px] font-mono">
            {formatNum(minY)}
          </text>
          <text x="36" y="142" textAnchor="start" className="fill-slate-400 text-[9px] font-mono">
            {formatNum(minX)}
          </text>
          <text x="340" y="142" textAnchor="end" className="fill-slate-400 text-[9px] font-mono">
            {formatNum(maxX)}
          </text>

          {pts.map((p, i) => {
            const cx = 42 + ((p.xVal - minX) / rangeX) * 292;
            const cy = 120 - ((p.yVal - minY) / rangeY) * 94;
            return (
              <circle
                key={i}
                cx={cx}
                cy={cy}
                r={hoveredIndex === i ? 6 : 4.5}
                fill="#10b981"
                fillOpacity="0.85"
                stroke="#ffffff"
                strokeWidth="1.2"
                className="cursor-pointer"
                onMouseEnter={() => setHoveredIndex(i)}
                onMouseLeave={() => setHoveredIndex(null)}
              >
                <title>{`(${formatNum(p.xVal)}, ${formatNum(p.yVal)})`}</title>
              </circle>
            );
          })}
        </svg>
      </div>
    );
  };

  const renderHistogram = () => {
    const vals = previewRows
      .map((r) => Number(r[x_column]))
      .filter((v) => !Number.isNaN(v) && Number.isFinite(v));

    if (vals.length === 0) return null;

    const minV = Math.min(...vals);
    const maxV = Math.max(...vals);
    const binCount = Math.min(5, Math.max(1, new Set(vals).size));
    const step = (maxV - minV) / binCount || 1;

    const bins = Array.from({ length: binCount }, (_, idx) => {
      const start = minV + idx * step;
      const end = idx === binCount - 1 ? maxV : start + step;
      return {
        label: `${formatNum(start)}–${formatNum(end)}`,
        count: 0,
      };
    });

    for (const v of vals) {
      let idx = Math.floor((v - minV) / step);
      if (idx >= binCount) idx = binCount - 1;
      if (idx < 0) idx = 0;
      bins[idx].count += 1;
    }

    const maxCount = Math.max(...bins.map((b) => b.count), 1);

    return (
      <div className="pt-2">
        <svg viewBox="0 0 360 160" className="w-full h-44">
          {bins.map((bin, i) => {
            const slotW = 310 / bins.length;
            const barW = Math.max(18, slotW - 6);
            const x = 30 + i * slotW + (slotW - barW) / 2;
            const h = Math.max(4, (bin.count / maxCount) * 104);
            const y = 124 - h;
            return (
              <g
                key={i}
                onMouseEnter={() => setHoveredIndex(i)}
                onMouseLeave={() => setHoveredIndex(null)}
                className="cursor-pointer"
              >
                <rect
                  x={x}
                  y={y}
                  width={barW}
                  height={h}
                  rx="3"
                  fill={hoveredIndex === i ? "#d97706" : "#f59e0b"}
                />
                <text
                  x={x + barW / 2}
                  y={y - 5}
                  textAnchor="middle"
                  className="fill-slate-600 text-[9px] font-mono font-semibold"
                >
                  {bin.count}
                </text>
                <text
                  x={x + barW / 2}
                  y={142}
                  textAnchor="middle"
                  className="fill-slate-500 text-[8px] font-mono"
                >
                  {bin.label.length > 13 ? `${bin.label.slice(0, 12)}…` : bin.label}
                </text>
                <title>{`Range ${bin.label}: ${bin.count} records`}</title>
              </g>
            );
          })}
          <line x1="24" y1="124" x2="348" y2="124" stroke="#e2e8f0" strokeWidth="1" />
        </svg>
      </div>
    );
  };

  let chartVisual = null;
  if (type === "pie") chartVisual = renderPie();
  else if (type === "bar") chartVisual = renderBar();
  else if (type === "line") chartVisual = renderLine();
  else if (type === "scatter") chartVisual = renderScatter();
  else if (type === "histogram") chartVisual = renderHistogram();

  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3 flex flex-col justify-between">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h4 className="font-bold text-slate-900 text-sm">{title}</h4>
          <p className="text-xs text-slate-500 font-mono mt-1">
            X: <span className="text-slate-800 font-semibold">{x_column}</span>
            {y_column && (
              <>
                {" "}
                &bull; Y: <span className="text-slate-800 font-semibold">{y_column}</span>
              </>
            )}
          </p>
        </div>
        <span
          className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-[11px] font-bold border shrink-0 ${meta.badge}`}
        >
          <ChartIcon className="w-3.5 h-3.5" />
          {meta.label}
        </span>
      </div>

      {chartVisual || (
        <div className="py-8 text-center text-xs text-slate-400 border-t border-slate-100">
          {t("noSuitableChart")}
        </div>
      )}
    </div>
  );
}

export default RecommendedChartCard;
