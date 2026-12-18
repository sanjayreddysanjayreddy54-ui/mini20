import React, { useState } from "react";
import { Search, Hash, Calendar, Tag, Key } from "lucide-react";

export function ColumnOverviewTable({ columns }) {
  const [searchTerm, setSearchTerm] = useState("");
  const [typeFilter, setTypeFilter] = useState("all");

  if (!columns || columns.length === 0) return null;

  const filteredColumns = columns.filter((col) => {
    const matchesSearch = col.name.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesType = typeFilter === "all" || col.friendly_type.toLowerCase() === typeFilter.toLowerCase();
    return matchesSearch && matchesType;
  });

  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden space-y-4">
      {/* Header & Controls */}
      <div className="px-6 pt-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h3 className="font-bold text-slate-900 text-base">Column Overview & Profiling</h3>
          <p className="text-xs text-slate-500 mt-0.5">
            Detected types, nullity ratios, distinct cardinality, and sample entries.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {/* Search Input */}
          <div className="relative">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              placeholder="Search column..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="pl-8 pr-3 py-1.5 text-xs rounded-xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500"
            />
          </div>

          {/* Type Filter */}
          <select
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value)}
            className="px-3 py-1.5 text-xs rounded-xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500 bg-white text-slate-700"
          >
            <option value="all">All Types ({columns.length})</option>
            <option value="numeric">Numeric</option>
            <option value="categorical">Categorical</option>
            <option value="datetime">DateTime</option>
            <option value="boolean">Boolean</option>
          </select>
        </div>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs text-slate-600">
          <thead className="bg-slate-50 text-[11px] font-bold uppercase tracking-wider text-slate-500 border-y border-slate-200">
            <tr>
              <th className="px-6 py-3">Column Name</th>
              <th className="px-6 py-3">Type</th>
              <th className="px-6 py-3">Missing Values</th>
              <th className="px-6 py-3">Unique Values</th>
              <th className="px-6 py-3">Sample Values</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {filteredColumns.map((col) => {
              const typeBadge = {
                Numeric: "bg-blue-50 text-blue-700 border-blue-200",
                Categorical: "bg-purple-50 text-purple-700 border-purple-200",
                DateTime: "bg-amber-50 text-amber-700 border-amber-200",
                Boolean: "bg-teal-50 text-teal-700 border-teal-200",
              }[col.friendly_type] || "bg-slate-50 text-slate-700 border-slate-200";

              return (
                <tr key={col.name} className="hover:bg-slate-50/70 transition-colors">
                  {/* Column Name + Badges */}
                  <td className="px-6 py-3.5 font-semibold text-slate-900">
                    <div className="flex items-center gap-2">
                      <span className="font-mono">{col.name}</span>
                      {col.is_id && (
                        <span className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded text-[10px] font-bold bg-amber-100 text-amber-800">
                          <Key className="w-2.5 h-2.5" /> ID
                        </span>
                      )}
                      {col.is_date && (
                        <span className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded text-[10px] font-bold bg-indigo-100 text-indigo-800">
                          <Calendar className="w-2.5 h-2.5" /> Date
                        </span>
                      )}
                    </div>
                  </td>

                  {/* Type */}
                  <td className="px-6 py-3.5">
                    <span className={`inline-flex px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wide border ${typeBadge}`}>
                      {col.friendly_type}
                    </span>
                    <span className="ml-1.5 text-[10px] text-slate-400 font-mono">({col.data_type})</span>
                  </td>

                  {/* Missing Values */}
                  <td className="px-6 py-3.5">
                    <div className="flex items-center gap-2">
                      <span className="font-mono font-medium text-slate-800">
                        {col.missing_count.toLocaleString()}
                      </span>
                      <span className={`text-[11px] font-bold ${col.missing_percentage > 20 ? "text-rose-600" : "text-slate-400"}`}>
                        ({col.missing_percentage}%)
                      </span>
                    </div>
                    {col.missing_percentage > 0 && (
                      <div className="w-24 bg-slate-100 h-1 rounded-full overflow-hidden mt-1">
                        <div
                          className={`h-full ${col.missing_percentage > 30 ? "bg-rose-500" : "bg-amber-400"}`}
                          style={{ width: `${col.missing_percentage}%` }}
                        />
                      </div>
                    )}
                  </td>

                  {/* Unique Values */}
                  <td className="px-6 py-3.5">
                    <span className="font-mono font-medium text-slate-800">
                      {col.unique_count.toLocaleString()}
                    </span>
                    <span className="ml-1 text-[11px] text-slate-400">({col.unique_percentage}%)</span>
                  </td>

                  {/* Sample Values */}
                  <td className="px-6 py-3.5">
                    <div className="flex flex-wrap gap-1 max-w-xs">
                      {col.sample_values && col.sample_values.length > 0 ? (
                        col.sample_values.map((val, i) => (
                          <span
                            key={i}
                            className="font-mono text-[10px] bg-slate-100 text-slate-700 px-1.5 py-0.5 rounded border border-slate-200/60 truncate max-w-[120px]"
                            title={String(val)}
                          >
                            {val === null ? <em className="text-slate-400">null</em> : String(val)}
                          </span>
                        ))
                      ) : (
                        <span className="text-slate-400 italic text-[11px]">No values</span>
                      )}
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default ColumnOverviewTable;
