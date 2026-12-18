import { useNavigate } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { useLanguage } from "./LanguageContext";

/**
 * Navigates back to the previous page/sheet in browser history when available,
 * falling back to `fallback` if entered directly with no prior in-app history.
 */
export default function BackButton({
  fallback = "/dashboard",
  label = null,
  iconOnly = false,
  className = "",
  title = null,
}) {
  const navigate = useNavigate();
  const { t } = useLanguage();

  const resolvedLabel = label ?? t("back");

  const handleBack = () => {
    const idx = window.history.state?.idx;
    if (typeof idx === "number" && idx > 0) {
      navigate(-1);
    } else {
      navigate(fallback);
    }
  };

  if (iconOnly) {
    return (
      <button
        type="button"
        onClick={handleBack}
        title={title || resolvedLabel}
        aria-label={resolvedLabel}
        className={
          className ||
          "p-2 rounded-xl text-slate-500 hover:text-slate-800 bg-white hover:bg-slate-50 border border-slate-200/80 transition-all shadow-sm"
        }
      >
        <ArrowLeft className="w-4 h-4" />
      </button>
    );
  }

  return (
    <button
      type="button"
      onClick={handleBack}
      title={title || resolvedLabel}
      className={
        className ||
        "inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-slate-600 hover:text-slate-900 bg-white hover:bg-slate-50 border border-slate-200 transition-all shadow-sm text-xs font-semibold"
      }
    >
      <ArrowLeft className="w-3.5 h-3.5" />
      {resolvedLabel}
    </button>
  );
}
