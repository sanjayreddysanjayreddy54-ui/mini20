import React from "react";
import { Link } from "react-router-dom";
import { Server, CheckCircle2, AlertCircle, RefreshCw, Layers, ShieldCheck, ArrowRight, UserPlus, LogIn } from "lucide-react";
import { useAuth } from "./AuthContext";
import { useLanguage } from "./LanguageContext";

export function HomePage({ healthData, loading, error, onRefetch }) {
  const isHealthy = !loading && !error && healthData?.status === "healthy";
  const { isAuthenticated, user } = useAuth();
  const { t } = useLanguage();

  return (
    <div className="space-y-8">
      {/* Hero Banner */}
      <div className="bg-white rounded-2xl border border-slate-200 p-8 shadow-sm">
        <div className="max-w-3xl">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-50 text-emerald-700 text-xs font-semibold mb-4 border border-emerald-200">
            Phase 2: Database & Authentication Active
          </div>
          <h2 className="text-3xl font-extrabold text-slate-900 tracking-tight">
            {t("platformTitle")}
          </h2>
          <p className="mt-3 text-base text-slate-600 leading-relaxed">
            {t("platformSubtitle")}
          </p>

          <div className="mt-6 flex flex-wrap gap-3">
            {isAuthenticated ? (
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-semibold text-sm shadow-md shadow-brand-500/20 transition-all"
              >
                {t("goToDashboard")} ({user?.name})
                <ArrowRight className="w-4 h-4" />
              </Link>
            ) : (
              <>
                <Link
                  to="/register"
                  className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-semibold text-sm shadow-md shadow-brand-500/20 transition-all"
                >
                  <UserPlus className="w-4 h-4" />
                  {t("createAccount")}
                </Link>
                <Link
                  to="/login"
                  className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-700 font-semibold text-sm shadow-sm transition-all"
                >
                  <LogIn className="w-4 h-4 text-slate-500" />
                  {t("signIn")}
                </Link>
              </>
            )}
          </div>
        </div>
      </div>

      {/* Backend Communication Card */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <div className="p-2 bg-indigo-50 text-indigo-600 rounded-lg">
                  <Server className="w-5 h-5" />
                </div>
                <h3 className="font-semibold text-slate-800">{t("apiDbStatus")}</h3>
              </div>
              <button
                onClick={onRefetch}
                disabled={loading}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-lg text-slate-700 hover:bg-slate-100 transition-colors border border-slate-200 disabled:opacity-50"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
                {t("testPing")}
              </button>
            </div>

            {loading ? (
              <div className="p-4 rounded-lg bg-slate-50 text-slate-500 text-sm flex items-center gap-2">
                <RefreshCw className="w-4 h-4 animate-spin text-brand-600" />
                Pinging FastAPI backend...
              </div>
            ) : isHealthy ? (
              <div className="p-4 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm space-y-1">
                <div className="flex items-center gap-2 font-medium">
                  <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                  Backend and SQLite Database Connected
                </div>
                <p className="text-xs text-emerald-700">
                  Authentication APIs live at <code className="font-mono bg-emerald-100/60 px-1 py-0.5 rounded">/api/auth/*</code>
                </p>
              </div>
            ) : (
              <div className="p-4 rounded-lg bg-rose-50 border border-rose-200 text-rose-800 text-sm space-y-1">
                <div className="flex items-center gap-2 font-medium">
                  <AlertCircle className="w-4 h-4 text-rose-600" />
                  Backend Connection Failed
                </div>
                <p className="text-xs text-rose-700">{error || "Ensure FastAPI is running on port 8000"}</p>
              </div>
            )}

            {/* Live Payload Details */}
            {healthData && (
              <div className="mt-4 pt-4 border-t border-slate-100 space-y-2 text-xs">
                <div className="flex justify-between text-slate-600">
                  <span className="font-medium">Service Name:</span>
                  <span className="font-mono text-slate-900">{healthData.service}</span>
                </div>
                <div className="flex justify-between text-slate-600">
                  <span className="font-medium">Auth Route Status:</span>
                  <span className="font-mono text-emerald-600 font-semibold">Active & Protected</span>
                </div>
                <div className="flex justify-between text-slate-600">
                  <span className="font-medium">ORM Models:</span>
                  <span className="font-mono text-slate-900">User, Dataset, Chat, Insight, Analysis, Report</span>
                </div>
              </div>
            )}
          </div>

          <div className="mt-6 pt-4 border-t border-slate-100 text-xs text-slate-500">
            Interactive API documentation:{" "}
            <a
              href="http://127.0.0.1:8000/docs"
              target="_blank"
              rel="noreferrer"
              className="text-brand-600 font-semibold hover:underline"
            >
              http://127.0.0.1:8000/docs
            </a>
          </div>
        </div>

        {/* Phase 2 Architecture Checklist */}
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 mb-4">
              <div className="p-2 bg-emerald-50 text-emerald-600 rounded-lg">
                <ShieldCheck className="w-5 h-5" />
              </div>
              <h3 className="font-semibold text-slate-800">Phase 2 Verification Checklist</h3>
            </div>

            <ul className="space-y-2.5 text-xs text-slate-600">
              <li className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
                <span><strong>SQLite + SQLAlchemy:</strong> 6 relational models with cascade integrity</span>
              </li>
              <li className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
                <span><strong>User Registration:</strong> Duplicate email check, email validation, bcrypt salt</span>
              </li>
              <li className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
                <span><strong>User Login & JWT:</strong> Signed JWT bearer token issued with 24h expiry</span>
              </li>
              <li className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
                <span><strong>Protected Routes:</strong> GET /api/auth/me rejects unauthenticated callers</span>
              </li>
              <li className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
                <span><strong>Frontend Auth:</strong> Context provider, token auto-attach, auto-redirect</span>
              </li>
            </ul>
          </div>

          <div className="mt-6 p-3 rounded-lg bg-slate-50 border border-slate-200/60 text-xs text-slate-600 flex items-center justify-between">
            <span>Next Phase: Dataset Upload & Automated BI Profiling</span>
            <ArrowRight className="w-4 h-4 text-slate-400" />
          </div>
        </div>
      </div>
    </div>
  );
}

export default HomePage;
