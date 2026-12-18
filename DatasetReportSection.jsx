import React, { useState } from "react";
import { Download, FileSpreadsheet, FileText } from "lucide-react";
import { buildInsights } from "./DatasetInsightsSection";
import { buildRecommendations } from "./DatasetRecommendationsSection";
import { useLanguage } from "./LanguageContext";
import { useNotifications } from "./NotificationContext";
import { formatCurrencyOrNumber } from "./currency";

function formatValue(val) {
  if (typeof val === "number") {
    return val.toLocaleString(undefined, { maximumFractionDigits: 2 });
  }
  return String(val);
}

function triggerDownload(blob, filename) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

function buildReportRows(report) {
  const rows = [
    ["Report Info", "Dataset", report.datasetName, (report.fileType || "").toUpperCase()],
    ["Report Info", "Generated On", report.generatedAt, ""],
    ["Dataset Summary", "Total Rows", String(report.summary.rows), "Records in dataset"],
    ["Dataset Summary", "Total Columns", String(report.summary.columns), "Attributes detected"],
    [
      "Dataset Summary",
      "Missing Values",
      String(report.summary.missingCells),
      `${report.summary.missingPct}% of cells`,
    ],
    [
      "Dataset Summary",
      "Duplicate Rows",
      String(report.summary.duplicateRows),
      `${report.summary.duplicatePct}% of rows`,
    ],
  ];

  if (report.kpis.length > 0) {
    for (const k of report.kpis) {
      rows.push(["Important KPIs", k.label, formatCurrencyOrNumber(k.value, k, report.currency), `Source: ${k.source_column}`]);
    }
  } else {
    rows.push(["Important KPIs", "Status", "None", "No standard business KPIs detected."]);
  }

  if (report.insights.length > 0) {
    report.insights.forEach((ins, idx) => {
      rows.push(["AI Insights", `Insight ${idx + 1}`, ins, ""]);
    });
  } else {
    rows.push(["AI Insights", "Status", "Not enough data for insights.", ""]);
  }

  if (report.recommendations.length > 0) {
    for (const rec of report.recommendations) {
      rows.push(["Recommendations", rec.title, rec.tag, rec.detail]);
    }
  } else {
    rows.push(["Recommendations", "Status", "Not enough data for recommendations.", ""]);
  }

  return rows;
}

function escapeCsvCell(value) {
  const str = String(value ?? "");
  if (/[",\r\n]/.test(str)) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

function escapeXml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&apos;");
}

function wrapText(text, maxChars = 88) {
  const words = String(text ?? "").split(/\s+/);
  const lines = [];
  let current = "";
  for (const word of words) {
    if (!current) {
      current = word;
    } else if (current.length + 1 + word.length <= maxChars) {
      current += " " + word;
    } else {
      lines.push(current);
      current = word;
    }
  }
  if (current) lines.push(current);
  return lines.length ? lines : [""];
}

function sanitizePdfText(text) {
  return String(text ?? "")
    .replace(/[^\x20-\x7E]/g, " ")
    .replace(/\\/g, "\\\\")
    .replace(/\(/g, "\\(")
    .replace(/\)/g, "\\)");
}

function buildPdfBlob(report) {
  const rawEntries = [
    { text: "GENBI BUSINESS INTELLIGENCE REPORT", bold: true, size: 15 },
    { text: `Dataset: ${report.datasetName} (${(report.fileType || "").toUpperCase()})`, bold: false, size: 10 },
    { text: `Generated: ${report.generatedAt}`, bold: false, size: 10 },
    { text: "", bold: false, size: 10 },
    { text: "1. DATASET SUMMARY", bold: true, size: 12 },
    { text: `- Total Rows: ${report.summary.rows.toLocaleString()}`, bold: false, size: 10 },
    { text: `- Total Columns: ${report.summary.columns.toLocaleString()}`, bold: false, size: 10 },
    { text: `- Missing Values: ${report.summary.missingCells.toLocaleString()} (${report.summary.missingPct}%)`, bold: false, size: 10 },
    { text: `- Duplicate Rows: ${report.summary.duplicateRows.toLocaleString()} (${report.summary.duplicatePct}%)`, bold: false, size: 10 },
    { text: "", bold: false, size: 10 },
    { text: "2. IMPORTANT KPIs", bold: true, size: 12 },
    ...(report.kpis.length > 0
      ? report.kpis.map((k) => ({
          text: `- ${k.label}: ${formatCurrencyOrNumber(k.value, k, report.currency).replace("₹", "INR ")} (Source: ${k.source_column})`,
          bold: false,
          size: 10,
        }))
      : [{ text: "- No standard business KPIs detected.", bold: false, size: 10 }]),
    { text: "", bold: false, size: 10 },
    { text: "3. AI INSIGHTS", bold: true, size: 12 },
    ...(report.insights.length > 0
      ? report.insights.map((ins) => ({ text: `- ${ins}`, bold: false, size: 10 }))
      : [{ text: "- Not enough data for insights.", bold: false, size: 10 }]),
    { text: "", bold: false, size: 10 },
    { text: "4. RECOMMENDATIONS", bold: true, size: 12 },
    ...(report.recommendations.length > 0
      ? report.recommendations.map((rec) => ({
          text: `- [${rec.tag}] ${rec.title}: ${rec.detail}`,
          bold: false,
          size: 10,
        }))
      : [{ text: "- Not enough data for recommendations.", bold: false, size: 10 }]),
  ];

  // Word-wrap entries into positioned lines across pages
  const wrappedLines = [];
  for (const entry of rawEntries) {
    if (!entry.text) {
      wrappedLines.push({ text: "", bold: false, size: 10 });
      continue;
    }
    const maxChars = entry.size >= 14 ? 65 : 86;
    for (const part of wrapText(entry.text, maxChars)) {
      wrappedLines.push({ text: part, bold: entry.bold, size: entry.size });
    }
  }

  const linesPerPage = 46;
  const pagesLines = [];
  for (let i = 0; i < wrappedLines.length; i += linesPerPage) {
    pagesLines.push(wrappedLines.slice(i, i + linesPerPage));
  }

  // Build PDF objects: 1=Catalog, 2=Pages, 3=Font regular, 4=Font bold, then per page: content + page
  const objects = [];
  const addObj = (content) => {
    objects.push(content);
    return objects.length;
  };

  const catalogId = addObj(""); // placeholder 1
  const pagesId = addObj(""); // placeholder 2
  const fontRegId = addObj("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>");
  const fontBoldId = addObj("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>");

  const pageIds = [];
  for (const pLines of pagesLines) {
    const streamCmds = ["BT"];
    let y = 760;
    for (const line of pLines) {
      const fontRef = line.bold ? "/F2" : "/F1";
      streamCmds.push(`${fontRef} ${line.size} Tf`);
      streamCmds.push(`1 0 0 1 48 ${y} Tm (${sanitizePdfText(line.text)}) Tj`);
      y -= line.size >= 14 ? 22 : 15;
    }
    streamCmds.push("ET");
    const streamStr = streamCmds.join("\n");
    const contentId = addObj(
      `<< /Length ${streamStr.length} >>\nstream\n${streamStr}\nendstream`
    );
    const pageId = addObj(
      `<< /Type /Page /Parent ${pagesId} 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 ${fontRegId} 0 R /F2 ${fontBoldId} 0 R >> >> /Contents ${contentId} 0 R >>`
    );
    pageIds.push(pageId);
  }

  objects[catalogId - 1] = `<< /Type /Catalog /Pages ${pagesId} 0 R >>`;
  objects[pagesId - 1] = `<< /Type /Pages /Kids [${pageIds.map((id) => `${id} 0 R`).join(" ")}] /Count ${pageIds.length} >>`;

  let pdf = "%PDF-1.4\n";
  const offsets = [0];
  for (let i = 0; i < objects.length; i++) {
    offsets.push(pdf.length);
    pdf += `${i + 1} 0 obj\n${objects[i]}\nendobj\n`;
  }

  const xrefOffset = pdf.length;
  pdf += `xref\n0 ${objects.length + 1}\n`;
  pdf += "0000000000 65535 f \n";
  for (let i = 1; i < offsets.length; i++) {
    pdf += `${String(offsets[i]).padStart(10, "0")} 00000 n \n`;
  }
  pdf += `trailer\n<< /Size ${objects.length + 1} /Root ${catalogId} 0 R >>\nstartxref\n${xrefOffset}\n%%EOF`;

  return new Blob([pdf], { type: "application/pdf" });
}

export function DatasetReportSection({ analytics, currency = "USD" }) {
  const { t, tf, translateKpiLabel } = useLanguage();
  const { addNotification } = useNotifications();
  const [generatedAt, setGeneratedAt] = useState(null);

  const handleGenerateReport = () => {
    if (!analytics) return;
    setGeneratedAt(new Date().toLocaleString());
    addNotification({
      title: "Report Generated",
      message: `Business report generated for '${analytics.filename}'.`,
      type: "success",
    });
  };

  const report =
    generatedAt && analytics
      ? (() => {
          const missing = analytics.missing_values || {};
          return {
            generatedAt,
            datasetName: analytics.filename,
            fileType: analytics.file_type,
            currency,
            summary: {
              rows: analytics.row_count || 0,
              columns: analytics.column_count || 0,
              missingCells: missing.total_missing_cells || 0,
              missingPct: missing.overall_missing_percentage || 0,
              duplicateRows: analytics.duplicate_rows || 0,
              duplicatePct: analytics.duplicate_percentage || 0,
            },
            kpis: analytics.kpis || [],
            insights: buildInsights(analytics, currency, { tf, translateKpiLabel }),
            recommendations: buildRecommendations(analytics, currency, {
              t,
              tf,
              translateKpiLabel,
            }),
          };
        })()
      : null;

  const buildAsciiReport = () => {
    if (!report) return null;
    return {
      ...report,
      insights: buildInsights(analytics, currency),
      recommendations: buildRecommendations(analytics, currency),
    };
  };

  const getSafeName = () => (report?.datasetName || "dataset").replace(/\.[^/.]+$/, "");

  const handleDownloadCsv = () => {
    if (!report) return;
    const headers = ["Section", "Metric / Title", "Value", "Details"];
    const rows = [headers, ...buildReportRows(report)];
    const csvContent = "\uFEFF" + rows.map((r) => r.map(escapeCsvCell).join(",")).join("\r\n");
    triggerDownload(
      new Blob([csvContent], { type: "text/csv;charset=utf-8;" }),
      `${getSafeName()}_genbi_report.csv`
    );
  };

  const handleDownloadExcel = () => {
    if (!report) return;
    const headers = ["Section", "Metric / Title", "Value", "Details"];
    const rows = [headers, ...buildReportRows(report)];
    const xmlRows = rows
      .map(
        (r, idx) =>
          `<Row>${r
            .map(
              (cell) =>
                `<Cell${idx === 0 ? ' ss:StyleID="Header"' : ""}><Data ss:Type="String">${escapeXml(
                  cell
                )}</Data></Cell>`
            )
            .join("")}</Row>`
      )
      .join("");

    const workbookXml = `<?xml version="1.0"?>
<?mso-application progid="Excel.Sheet"?>
<Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet"
 xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet">
 <Styles>
  <Style ss:ID="Header">
   <Font ss:Bold="1"/>
  </Style>
 </Styles>
 <Worksheet ss:Name="GenBI Report">
  <Table>${xmlRows}</Table>
 </Worksheet>
</Workbook>`;

    triggerDownload(
      new Blob([workbookXml], { type: "application/vnd.ms-excel;charset=utf-8;" }),
      `${getSafeName()}_genbi_report.xls`
    );
  };

  const handleDownloadPdf = () => {
    const pdfReport = buildAsciiReport();
    if (!pdfReport) return;
    const pdfBlob = buildPdfBlob(pdfReport);
    triggerDownload(pdfBlob, `${getSafeName()}_genbi_report.pdf`);
  };

  return (
    <section className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 pb-3 border-b border-slate-100">
        <div>
          <h3 className="text-base font-bold text-slate-900 flex items-center gap-2">
            <FileText className="w-4 h-4 text-brand-600" />
            {t("reports")}
          </h3>
          <p className="text-xs text-slate-500 mt-0.5">
            {t("reportsSubtitle")}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={handleGenerateReport}
            className="inline-flex items-center gap-1.5 px-4 py-2 text-xs font-semibold rounded-xl text-white bg-brand-600 hover:bg-brand-700 shadow-sm transition-colors"
          >
            <FileText className="w-3.5 h-3.5" />
            {report ? t("regenerateReport") : t("generateReport")}
          </button>

          {report && (
            <>
              <button
                type="button"
                onClick={handleDownloadCsv}
                className="inline-flex items-center gap-1.5 px-3 py-2 text-xs font-semibold rounded-xl text-amber-700 bg-amber-50 hover:bg-amber-100 border border-amber-200 transition-colors"
              >
                <Download className="w-3.5 h-3.5" />
                CSV
              </button>
              <button
                type="button"
                onClick={handleDownloadExcel}
                className="inline-flex items-center gap-1.5 px-3 py-2 text-xs font-semibold rounded-xl text-emerald-700 bg-emerald-50 hover:bg-emerald-100 border border-emerald-200 transition-colors"
              >
                <FileSpreadsheet className="w-3.5 h-3.5" />
                Excel
              </button>
              <button
                type="button"
                onClick={handleDownloadPdf}
                className="inline-flex items-center gap-1.5 px-3 py-2 text-xs font-semibold rounded-xl text-rose-700 bg-rose-50 hover:bg-rose-100 border border-rose-200 transition-colors"
              >
                <Download className="w-3.5 h-3.5" />
                PDF
              </button>
            </>
          )}
        </div>
      </div>

      {!report ? (
        <p className="text-xs text-slate-500 py-2">
          {tf("reportPromptMsg", { btn: t("generateReport") })}
        </p>
      ) : (
        <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-5 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-200">
            <div>
              <h4 className="text-sm font-bold text-slate-900">
                {tf("executiveSummary", { name: report.datasetName })}
              </h4>
              <p className="text-[11px] text-slate-500 mt-0.5">
                {tf("generatedOn", { time: report.generatedAt })}
              </p>
            </div>
            <span className="text-[11px] font-bold uppercase px-2 py-0.5 rounded bg-white border border-slate-200 text-slate-600">
              {report.fileType}
            </span>
          </div>

          {/* Dataset Summary */}
          <div className="space-y-1.5">
            <h5 className="text-xs font-bold uppercase tracking-wider text-slate-500">
              {t("datasetSummary")}
            </h5>
            <p className="text-xs sm:text-sm text-slate-700">
              {tf("reportSummaryLine", {
                rows: report.summary.rows.toLocaleString(),
                cols: report.summary.columns.toLocaleString(),
                missing: report.summary.missingCells.toLocaleString(),
                missingPct: report.summary.missingPct,
                dups: report.summary.duplicateRows.toLocaleString(),
                dupPct: report.summary.duplicatePct,
              })}
            </p>
          </div>

          {/* Important KPIs */}
          <div className="space-y-1.5">
            <h5 className="text-xs font-bold uppercase tracking-wider text-slate-500">
              {t("kpis")}
            </h5>
            {report.kpis.length === 0 ? (
              <p className="text-xs text-slate-500">{t("noKpisDetected")}</p>
            ) : (
              <div className="flex flex-wrap gap-2">
                {report.kpis.map((kpi) => (
                  <span
                    key={kpi.key}
                    className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg bg-white border border-slate-200 text-xs text-slate-800"
                  >
                    <span className="text-slate-500">{translateKpiLabel(kpi.label)}:</span>
                    <strong className="font-bold">{formatCurrencyOrNumber(kpi.value, kpi, report.currency)}</strong>
                  </span>
                ))}
              </div>
            )}
          </div>

          {/* AI Insights */}
          <div className="space-y-1.5">
            <h5 className="text-xs font-bold uppercase tracking-wider text-slate-500">
              {t("aiInsights")}
            </h5>
            {report.insights.length === 0 ? (
              <p className="text-xs text-slate-500">{t("notEnoughInsights")}</p>
            ) : (
              <ul className="list-disc pl-5 space-y-1 text-xs sm:text-sm text-slate-700">
                {report.insights.map((ins, i) => (
                  <li key={i}>{ins}</li>
                ))}
              </ul>
            )}
          </div>

          {/* Recommendations */}
          <div className="space-y-1.5">
            <h5 className="text-xs font-bold uppercase tracking-wider text-slate-500">
              {t("recommendations")}
            </h5>
            {report.recommendations.length === 0 ? (
              <p className="text-xs text-slate-500">{t("notEnoughRecs")}</p>
            ) : (
              <ul className="list-disc pl-5 space-y-1 text-xs sm:text-sm text-slate-700">
                {report.recommendations.map((rec, i) => (
                  <li key={i}>
                    <strong className="text-slate-900">{rec.title}:</strong> {rec.detail}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}
    </section>
  );
}

export default DatasetReportSection;
