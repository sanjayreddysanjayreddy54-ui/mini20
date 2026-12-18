import React, { useCallback, useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import {
  Activity,
  AlertCircle,
  ArrowLeft,
  BarChart3,
  ChevronLeft,
  ChevronRight,
  FileSpreadsheet,
  RefreshCw,
  Search,
  Table2,
} from "lucide-react";
import { getDatasetRows, saveSearchHistory } from "./datasetService";
import { useLanguage } from "./LanguageContext";
import { useAssistant } from "./AssistantContext";
import BackButton from "./BackButton";

export function DatasetViewPage() {
  const { id } = useParams();
  const [searchParams, setSearchParams] = useSearchParams();
  const initialSearch = searchParams.get("search") || "";
  const { t } = useLanguage();
  const { refreshHistory } = useAssistant();
  const [data, setData] = useState(null);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(50);
  const [searchInput, setSearchInput] = useState(initialSearch);
  const [searchQuery, setSearchQuery] = useState(initialSearch);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const paramSearch = searchParams.get("search") || "";
    if (paramSearch !== searchQuery) {
      setSearchInput(paramSearch);
      setSearchQuery(paramSearch);
      setPage(1);
    }
  }, [searchParams, searchQuery]);

  const fetchRows = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await getDatasetRows(id, {
        page,
        pageSize,
        search: searchQuery,
      });
      setData(res);
      return res;
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to load uploaded dataset.");
      return null;
    } finally {
      setLoading(false);
    }
  }, [id, page, pageSize, searchQuery]);

  useEffect(() => {
    fetchRows();
  }, [fetchRows]);

  const handleSearchSubmit = async (e) => {
    e.preventDefault();
    const cleaned = searchInput.trim();
    setPage(1);
    setSearchQuery(cleaned);
    if (cleaned) {
      setSearchParams({ search: cleaned });
      try {
        const res = await getDatasetRows(id, { page: 1, pageSize, search: cleaned });
        setData(res);
        await saveSearchHistory({
          datasetId: id,
          query: cleaned,
          matchedRows: res?.filtered_rows ?? 0,
        });
        refreshHistory();
      } catch {
        // Ignore history save failure silently
      }
    } else {
      setSearchParams({});
    }
  };

  if (loading && !data) {
    return (
      <div className="min-h-[50vh] flex flex-col items-center justify-center space-y-2">
        <div className="w-8 h-8 border-2 border-brand-600 border-t-transparent rounded-full animate-spin" />
        <p className="text-sm font-semibold text-slate-700">Loading uploaded dataset...</p>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="max-w-xl mx-auto py-12 text-center space-y-4">
        <div className="w-12 h-12 rounded-2xl bg-rose-50 text-rose-600 flex items-center justify-center mx-auto">
          <AlertCircle className="w-6 h-6" />
        </div>
        <h3 className="text-lg font-bold text-slate-900">View Dataset Error</h3>
        <p className="text-sm text-slate-600">{error || "Could not load dataset rows."}</p>
        <Link
          to="/datasets"
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-slate-900 text-white text-xs font-semibold"
        >
          <ArrowLeft className="w-4 h-4" />
          {t("back")}
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6 pb-12">
      {/* Header Bar */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 pb-4 border-b border-slate-200">
        <div className="flex items-center gap-3">
          <BackButton fallback={`/datasets/${id}/dashboard`} />
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-xl sm:text-2xl font-bold text-slate-900 tracking-tight flex items-center gap-2">
                <FileSpreadsheet className="w-6 h-6 text-brand-600" />
                {data.filename}
              </h2>
              <span className="px-2 py-0.5 rounded text-[11px] font-bold uppercase tracking-wide bg-slate-100 text-slate-700 border border-slate-200">
                {data.file_type}
              </span>
            </div>
            <p className="text-xs text-slate-500 mt-1">
              {t("viewDatasetTitle")} &bull; {data.total_rows.toLocaleString()} {t("rows")} &bull;{" "}
              {data.column_count} {t("columns")}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Link
            to={`/datasets/${id}/dashboard`}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold rounded-xl text-white bg-slate-900 hover:bg-slate-800 shadow-sm transition-colors"
          >
            <BarChart3 className="w-3.5 h-3.5" />
            {t("biDashboardBtn")}
          </Link>
          <Link
            to={`/datasets/${id}/profile`}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold rounded-xl text-white bg-brand-600 hover:bg-brand-700 shadow-sm transition-colors"
          >
            <Activity className="w-3.5 h-3.5" />
            {t("profileDatasetBtn")}
          </Link>
          <button
            onClick={fetchRows}
            disabled={loading}
            className="p-2 rounded-xl text-slate-600 hover:bg-slate-100 border border-slate-200 transition-colors"
            title={t("refresh")}
          >
            <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} />
          </button>
        </div>
      </div>

      {/* Search & Page Size Bar */}
      <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <form onSubmit={handleSearchSubmit} className="flex items-center gap-2 flex-1 max-w-md">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              placeholder="Search any value across rows..."
              className="w-full pl-9 pr-3 py-2 text-xs rounded-xl border border-slate-200 bg-slate-50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-brand-500/20"
            />
          </div>
          <button
            type="submit"
            className="px-3.5 py-2 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold transition-colors"
          >
            Search
          </button>
          {searchQuery && (
            <button
              type="button"
              onClick={() => {
                setSearchInput("");
                setSearchQuery("");
                setPage(1);
              }}
              className="px-2.5 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-slate-600 hover:bg-slate-100"
            >
              Clear
            </button>
          )}
        </form>

        <div className="flex items-center gap-3 text-xs text-slate-600">
          <div className="flex items-center gap-1.5">
            <span>Rows/page:</span>
            <select
              value={pageSize}
              onChange={(e) => {
                setPageSize(Number(e.target.value));
                setPage(1);
              }}
              className="px-2 py-1 rounded-lg border border-slate-200 bg-slate-50 font-semibold focus:outline-none"
            >
              <option value={25}>25</option>
              <option value={50}>50</option>
              <option value={100}>100</option>
              <option value={200}>200</option>
            </select>
          </div>
          <span className="font-mono text-slate-500">
            {data.filtered_rows.toLocaleString()} matching rows
          </span>
        </div>
      </div>

      {/* Full Paginated Data Table */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
          <h3 className="font-bold text-slate-900 text-sm flex items-center gap-2">
            <Table2 className="w-4 h-4 text-brand-600" />
            Uploaded Dataset Records
          </h3>
          <span className="text-xs text-slate-500 font-mono">
            Page {data.page} of {data.total_pages}
          </span>
        </div>

        <div className="overflow-x-auto max-h-[65vh]">
          <table className="w-full text-left text-xs text-slate-700 font-mono">
            <thead className="bg-slate-50 text-[11px] font-bold uppercase tracking-wider text-slate-500 border-b border-slate-200 font-sans sticky top-0 z-10">
              <tr>
                <th className="px-4 py-3 text-slate-400">#</th>
                {data.columns.map((col) => (
                  <th key={col} className="px-4 py-3 whitespace-nowrap">
                    <div>{col}</div>
                    <div className="text-[10px] text-brand-600 font-normal lowercase font-mono">
                      {data.data_types[col]}
                    </div>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.rows.length === 0 ? (
                <tr>
                  <td colSpan={data.columns.length + 1} className="px-6 py-10 text-center text-slate-400 font-sans">
                    No matching rows found.
                  </td>
                </tr>
              ) : (
                data.rows.map((row, idx) => (
                  <tr key={idx} className="hover:bg-slate-50/70 transition-colors">
                    <td className="px-4 py-3 text-slate-400 font-sans">
                      {data.start_index + idx}
                    </td>
                    {data.columns.map((col) => {
                      const val = row[col];
                      return (
                        <td key={col} className="px-4 py-3 whitespace-nowrap">
                          {val === null || val === undefined ? (
                            <span className="text-slate-300 italic">null</span>
                          ) : (
                            String(val)
                          )}
                        </td>
                      );
                    })}
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination Footer */}
        <div className="px-6 py-3.5 border-t border-slate-100 bg-slate-50/60 flex items-center justify-between text-xs">
          <span className="text-slate-500">
            Showing rows {data.start_index}–
            {Math.min(data.start_index + data.rows.length - 1, data.filtered_rows)} of{" "}
            {data.filtered_rows.toLocaleString()}
          </span>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={page <= 1 || loading}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-200 bg-white text-slate-700 font-semibold hover:bg-slate-100 disabled:opacity-40"
            >
              <ChevronLeft className="w-3.5 h-3.5" />
              Prev
            </button>
            <button
              type="button"
              disabled={page >= data.total_pages || loading}
              onClick={() => setPage((p) => Math.min(data.total_pages, p + 1))}
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-200 bg-white text-slate-700 font-semibold hover:bg-slate-100 disabled:opacity-40"
            >
              Next
              <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

export default DatasetViewPage;
