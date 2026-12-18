import {
  Activity,
  BarChart3,
  Database,
  FileText,
  Lightbulb,
  MessageSquare,
  ShieldCheck,
  UploadCloud,
} from "lucide-react";

export const PROJECT_TASKS = [
  {
    key: "auth",
    titleKey: "task_auth_title",
    descKey: "task_auth_desc",
    title: "Authentication & Security",
    description: "JWT Login, Registration, Forgot Password, and User Access",
    to: "/dashboard",
    icon: ShieldCheck,
    color: "text-emerald-600 bg-emerald-50 border-emerald-200",
  },
  {
    key: "upload",
    titleKey: "task_upload_title",
    descKey: "task_upload_desc",
    title: "Dataset Upload",
    description: "Upload CSV & Excel (.xlsx, .xls) business datasets",
    to: "/datasets",
    icon: UploadCloud,
    color: "text-brand-600 bg-brand-50 border-brand-200",
  },
  {
    key: "manage",
    titleKey: "task_manage_title",
    descKey: "task_manage_desc",
    title: "Dataset Management & View",
    description: "View full uploaded datasets, preview rows, and manage files",
    to: "/datasets",
    datasetPath: (id) => `/datasets/${id}/view`,
    icon: Database,
    color: "text-blue-600 bg-blue-50 border-blue-200",
  },
  {
    key: "profile",
    titleKey: "task_profile_title",
    descKey: "task_profile_desc",
    title: "Automated Dataset Profiling",
    description: "Data Quality Score, missing values, duplicates, and column stats",
    to: "/datasets",
    datasetPath: (id) => `/datasets/${id}/profile`,
    icon: Activity,
    color: "text-purple-600 bg-purple-50 border-purple-200",
  },
  {
    key: "charts",
    titleKey: "task_charts_title",
    descKey: "task_charts_desc",
    title: "Interactive BI Dashboard & Charts",
    description: "Auto-detected KPIs, USD/INR switch, and interactive charts",
    to: "/datasets",
    datasetPath: (id) => `/datasets/${id}/dashboard?sheet=charts`,
    icon: BarChart3,
    color: "text-indigo-600 bg-indigo-50 border-indigo-200",
  },
  {
    key: "assistant",
    titleKey: "task_assistant_title",
    descKey: "task_assistant_desc",
    title: "Natural-Language AI Assistant",
    description: "Google Gemini chat, Mic voice input, and 6 languages",
    to: "/datasets",
    datasetPath: (id) => `/datasets/${id}/dashboard?assistant=1`,
    icon: MessageSquare,
    color: "text-sky-600 bg-sky-50 border-sky-200",
  },
  {
    key: "insights",
    titleKey: "task_insights_title",
    descKey: "task_insights_desc",
    title: "AI Insights & Recommendations",
    description: "Automated findings and actionable decision-support cards",
    to: "/datasets",
    datasetPath: (id) => `/datasets/${id}/dashboard?sheet=insights`,
    icon: Lightbulb,
    color: "text-amber-600 bg-amber-50 border-amber-200",
  },
  {
    key: "reports",
    titleKey: "task_reports_title",
    descKey: "task_reports_desc",
    title: "Business Reports",
    description: "Generate and download CSV, Excel, and PDF reports",
    to: "/datasets",
    datasetPath: (id) => `/datasets/${id}/dashboard?sheet=reports`,
    icon: FileText,
    color: "text-rose-600 bg-rose-50 border-rose-200",
  },
];

export function resolveTaskPath(task, isAuthenticated, datasetId = null) {
  if (!isAuthenticated) {
    return "/login";
  }
  if (datasetId && task.datasetPath) {
    return task.datasetPath(datasetId);
  }
  return task.to;
}
