import React, { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import {
  Bell,
  Sparkles,
  Database,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Sun,
  Globe,
} from "lucide-react";
import { APP_NAME } from "./constants";
import ProjectMenuSheet from "./ProjectMenuSheet";
import NotificationsSheet from "./NotificationsSheet";
import HistorySheet from "./HistorySheet";
import { useAuth } from "./AuthContext";
import { useTheme } from "./ThemeContext";
import { useLanguage } from "./LanguageContext";
import { useNotifications } from "./NotificationContext";
import { useAssistant } from "./AssistantContext";

export function Header({ isConnected, loading, version }) {
  const { user, isAuthenticated, logout } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const { language, setLanguage, languages, t } = useLanguage();
  const { unreadCount } = useNotifications();
  const { openHistory, historyOpen, closeHistory, historyItems } = useAssistant();
  const [menuOpen, setMenuOpen] = useState(false);
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const location = useLocation();

  const isActive = (path) => location.pathname === path;

  return (
    <>
      <header className="border-b border-slate-200 bg-white/80 backdrop-blur sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-2">
          <div className="flex items-center gap-6">
            <Link to="/" className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-brand-600 to-indigo-500 flex items-center justify-center text-white shadow-md shadow-brand-500/20">
                <Sparkles className="w-5 h-5" />
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <h1 className="text-lg font-bold text-slate-900 tracking-tight">{APP_NAME}</h1>
                  <span className="text-[10px] font-semibold tracking-wider uppercase px-2 py-0.5 rounded bg-brand-50 text-brand-700 border border-brand-100">
                    GenBI v1.0
                  </span>
                </div>
                <p className="text-xs text-slate-500 hidden sm:block">{t("appSubtitle")}</p>
              </div>
            </Link>

            {/* Navigation Links for Authenticated Users */}
            {isAuthenticated && (
              <nav className="hidden md:flex items-center gap-1">
                <Link
                  to="/dashboard"
                  className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
                    isActive("/dashboard")
                      ? "bg-slate-100 text-slate-900"
                      : "text-slate-600 hover:text-slate-900 hover:bg-slate-50"
                  }`}
                >
                  <LayoutDashboard className="w-3.5 h-3.5" />
                  {t("dashboard")}
                </Link>
                <Link
                  to="/datasets"
                  className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
                    isActive("/datasets")
                      ? "bg-slate-100 text-slate-900"
                      : "text-slate-600 hover:text-slate-900 hover:bg-slate-50"
                  }`}
                >
                  <Database className="w-3.5 h-3.5" />
                  {t("datasets")}
                </Link>
              </nav>
            )}
          </div>

          <div className="flex items-center gap-2 sm:gap-3">
            {/* Pan-Indian Language Selector */}
            <div className="inline-flex items-center gap-1.5 px-2 py-1 rounded-lg border border-slate-200 bg-white text-slate-700">
              <Globe className="w-3.5 h-3.5 text-brand-600 shrink-0" />
              <select
                aria-label="Select Language"
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="bg-transparent text-xs font-semibold text-slate-700 focus:outline-none cursor-pointer pr-1"
              >
                {languages.map((lang) => (
                  <option key={lang.code} value={lang.code}>
                    {lang.native}
                  </option>
                ))}
              </select>
            </div>

            {/* Brightness Mode Toggle (Light / Dark) */}
            <button
              type="button"
              onClick={toggleTheme}
              title={isDark ? "Switch to Light Mode" : "Switch to Dark Mode"}
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-100 text-slate-700 text-xs font-semibold transition-colors"
            >
              {isDark ? (
                <Sun className="w-3.5 h-3.5 text-amber-400" />
              ) : (
                <Moon className="w-3.5 h-3.5 text-indigo-600" />
              )}
              <span className="hidden lg:inline">{isDark ? t("light") : t("dark")}</span>
            </button>

            {/* Notifications Bell Trigger */}
            <button
              type="button"
              onClick={() => setNotificationsOpen(true)}
              title={t("notifications")}
              className="relative inline-flex items-center justify-center p-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-100 text-slate-700 transition-colors"
            >
              <Bell className="w-4 h-4 text-brand-600" />
              {unreadCount > 0 && (
                <span className="absolute -top-1.5 -right-1.5 min-w-[16px] h-4 px-1 rounded-full bg-rose-500 text-white text-[10px] font-bold flex items-center justify-center shadow-sm">
                  {unreadCount > 9 ? "9+" : unreadCount}
                </span>
              )}
            </button>

            {/* History Trigger */}
            <button
              type="button"
              onClick={openHistory}
              title="Open Saved Search & Chat History"
              className="relative inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-100 text-slate-700 text-xs font-semibold transition-colors"
            >
              <History className="w-3.5 h-3.5 text-brand-600" />
              <span className="hidden lg:inline">{t("history")}</span>
              {historyItems.length > 0 && (
                <span className="px-1.5 py-0.2 rounded-full bg-brand-50 text-brand-700 border border-brand-200 text-[10px] font-bold">
                  {historyItems.length > 99 ? "99+" : historyItems.length}
                </span>
              )}
            </button>

            {/* Project Menu / Tasks Sheet Trigger */}
            <button
              type="button"
              onClick={() => setMenuOpen(true)}
              title="Open Project Menu & Tasks"
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-100 text-slate-700 text-xs font-semibold transition-colors"
            >
              <Menu className="w-3.5 h-3.5 text-brand-600" />
              <span className="hidden sm:inline">{t("menu")}</span>
            </button>

            {isAuthenticated ? (
              <div className="flex items-center gap-2 sm:gap-3 pl-2 sm:pl-3 border-l border-slate-200">
                <Link
                  to="/dashboard"
                  className="flex items-center gap-2 text-xs font-semibold text-slate-700 hover:text-brand-600 transition-colors"
                >
                  <div className="w-7 h-7 rounded-full bg-brand-100 text-brand-700 flex items-center justify-center font-bold">
                    {user?.name ? user.name.charAt(0).toUpperCase() : "U"}
                  </div>
                  <span className="hidden sm:inline">{user?.name}</span>
                </Link>
                <button
                  onClick={logout}
                  title="Sign out"
                  className="p-1.5 rounded-lg text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition-colors"
                >
                  <LogOut className="w-4 h-4" />
                </button>
              </div>
            ) : (
              <div className="flex items-center gap-2 pl-2 sm:pl-3 border-l border-slate-200">
                <Link
                  to="/login"
                  className="px-3 py-1.5 text-xs font-semibold text-slate-700 hover:text-brand-600 transition-colors"
                >
                  {t("signIn")}
                </Link>
                <Link
                  to="/register"
                  className="px-3 py-1.5 text-xs font-semibold rounded-lg bg-brand-600 hover:bg-brand-700 text-white shadow-sm transition-colors"
                >
                  {t("register")}
                </Link>
              </div>
            )}
          </div>
        </div>
      </header>

      <ProjectMenuSheet isOpen={menuOpen} onClose={() => setMenuOpen(false)} />
      <HistorySheet isOpen={historyOpen} onClose={closeHistory} />
      <NotificationsSheet
        isOpen={notificationsOpen}
        onClose={() => setNotificationsOpen(false)}
      />
    </>
  );
}

export default Header;
