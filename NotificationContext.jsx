import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { useAuth } from "./AuthContext";
import { getTrendingNotifications } from "./datasetService";
import { USD_TO_INR_RATE } from "./currency";

const STORAGE_KEY = "genbi_notifications";
const READ_TREND_IDS_KEY = "genbi_read_trend_ids";
const DISMISSED_TREND_IDS_KEY = "genbi_dismissed_trend_ids";

const NotificationContext = createContext(null);

function formatTrendAmount(val, isMonetary, currency) {
  if (typeof val !== "number" || Number.isNaN(val)) return "";
  if (!isMonetary) {
    return val.toLocaleString(undefined, { maximumFractionDigits: 2 });
  }
  const converted = currency === "INR" ? val * USD_TO_INR_RATE : val;
  if (currency === "INR") {
    return `₹${converted.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
  }
  return `$${converted.toLocaleString("en-US", { maximumFractionDigits: 2 })}`;
}

function buildTrendingNotificationItem(raw, currency, readIds, dismissedIds) {
  if (!raw || dismissedIds.has(raw.id)) return null;

  let message = "";
  if (raw.kind === "trending_item") {
    const valStr =
      raw.metric_value !== null && raw.metric_value !== undefined
        ? ` (${raw.metric_column || "Total"}: ${formatTrendAmount(raw.metric_value, raw.is_monetary, currency)})`
        : "";
    const shareStr = raw.share_pct !== null && raw.share_pct !== undefined ? ` — ${raw.share_pct}% share` : "";
    const countStr = raw.order_count ? ` across ${raw.order_count.toLocaleString()} orders` : "";
    message = `Top trending ${raw.item_column}: '${raw.item_name}'${valStr}${shareStr}${countStr}.`;
  } else {
    const totalStr =
      raw.metric_value !== null && raw.metric_value !== undefined
        ? `${raw.label || "Total Sales"}: ${formatTrendAmount(raw.metric_value, raw.is_monetary, currency)}`
        : raw.label || "Sales summary ready";
    const peakStr =
      raw.peak_period && raw.peak_value !== null && raw.peak_value !== undefined
        ? ` | Peak month ${raw.peak_period}: ${formatTrendAmount(raw.peak_value, raw.is_monetary, currency)}`
        : "";
    const trendStr =
      raw.trend_pct !== null && raw.trend_pct !== undefined
        ? ` (${raw.trend_pct > 0 ? "+" : ""}${raw.trend_pct}% latest change)`
        : "";
    const regionStr = raw.top_region ? ` | Top region: ${raw.top_region}` : "";
    message = `${totalStr}${peakStr}${trendStr}${regionStr}.`;
  }

  return {
    id: raw.id,
    kind: raw.kind,
    datasetId: raw.dataset_id,
    datasetName: raw.dataset_name,
    title: raw.title,
    message,
    type: raw.kind === "trending_item" ? "success" : "info",
    read: readIds.has(raw.id),
    isTrending: true,
    rawTrending: raw,
    createdAt: raw.created_at || new Date().toISOString(),
  };
}

export function NotificationProvider({ children }) {
  const { isAuthenticated } = useAuth();
  const [activityNotifications, setActivityNotifications] = useState(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved) {
        const parsed = JSON.parse(saved);
        if (Array.isArray(parsed)) return parsed;
      }
    } catch {
      // Ignore storage errors
    }
    return [
      {
        id: "welcome-1",
        title: "Welcome to GenBI",
        message: "Upload a CSV or Excel dataset to explore BI dashboards, AI insights, and trending alerts.",
        type: "info",
        read: false,
        createdAt: new Date().toISOString(),
      },
    ];
  });

  const [trendingRaw, setTrendingRaw] = useState([]);
  const [trendingLoading, setTrendingLoading] = useState(false);

  const [readTrendIds, setReadTrendIds] = useState(() => {
    try {
      const saved = JSON.parse(localStorage.getItem(READ_TREND_IDS_KEY) || "[]");
      return new Set(Array.isArray(saved) ? saved : []);
    } catch {
      return new Set();
    }
  });

  const [dismissedTrendIds, setDismissedTrendIds] = useState(() => {
    try {
      const saved = JSON.parse(localStorage.getItem(DISMISSED_TREND_IDS_KEY) || "[]");
      return new Set(Array.isArray(saved) ? saved : []);
    } catch {
      return new Set();
    }
  });

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(activityNotifications.slice(0, 30)));
    } catch {
      // Ignore storage errors
    }
  }, [activityNotifications]);

  useEffect(() => {
    try {
      localStorage.setItem(READ_TREND_IDS_KEY, JSON.stringify(Array.from(readTrendIds).slice(-100)));
    } catch {
      // Ignore storage errors
    }
  }, [readTrendIds]);

  useEffect(() => {
    try {
      localStorage.setItem(DISMISSED_TREND_IDS_KEY, JSON.stringify(Array.from(dismissedTrendIds).slice(-100)));
    } catch {
      // Ignore storage errors
    }
  }, [dismissedTrendIds]);

  const refreshTrendingNotifications = useCallback(async () => {
    if (!isAuthenticated) {
      setTrendingRaw([]);
      return [];
    }
    setTrendingLoading(true);
    try {
      const data = await getTrendingNotifications(5);
      const list = Array.isArray(data) ? data : [];
      setTrendingRaw(list);
      return list;
    } catch {
      return [];
    } finally {
      setTrendingLoading(false);
    }
  }, [isAuthenticated]);

  useEffect(() => {
    if (isAuthenticated) {
      refreshTrendingNotifications();
    } else {
      setTrendingRaw([]);
    }
  }, [isAuthenticated, refreshTrendingNotifications]);

  const getSavedCurrency = () => {
    try {
      return localStorage.getItem("genbi_currency") === "INR" ? "INR" : "USD";
    } catch {
      return "USD";
    }
  };

  const currency = getSavedCurrency();
  const trendingNotifications = trendingRaw
    .map((item) => buildTrendingNotificationItem(item, currency, readTrendIds, dismissedTrendIds))
    .filter(Boolean);

  const notifications = [...trendingNotifications, ...activityNotifications].slice(0, 40);

  const addNotification = useCallback(({ title, message, type = "info", datasetId = null }) => {
    const newItem = {
      id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
      title,
      message,
      type,
      datasetId,
      read: false,
      createdAt: new Date().toISOString(),
    };
    setActivityNotifications((prev) => [newItem, ...prev].slice(0, 30));
  }, []);

  const markAsRead = useCallback((id) => {
    if (String(id).startsWith("trend-")) {
      setReadTrendIds((prev) => {
        const next = new Set(prev);
        next.add(id);
        return next;
      });
      return;
    }
    setActivityNotifications((prev) =>
      prev.map((n) => (n.id === id ? { ...n, read: true } : n))
    );
  }, []);

  const markAllAsRead = useCallback(() => {
    setReadTrendIds((prev) => {
      const next = new Set(prev);
      trendingRaw.forEach((t) => next.add(t.id));
      return next;
    });
    setActivityNotifications((prev) => prev.map((n) => ({ ...n, read: true })));
  }, [trendingRaw]);

  const clearNotifications = useCallback(() => {
    setDismissedTrendIds((prev) => {
      const next = new Set(prev);
      trendingRaw.forEach((t) => next.add(t.id));
      return next;
    });
    setActivityNotifications([]);
  }, [trendingRaw]);

  const unreadCount = notifications.filter((n) => !n.read).length;

  return (
    <NotificationContext.Provider
      value={{
        notifications,
        unreadCount,
        trendingLoading,
        addNotification,
        refreshTrendingNotifications,
        markAsRead,
        markAllAsRead,
        clearNotifications,
      }}
    >
      {children}
    </NotificationContext.Provider>
  );
}

export function useNotifications() {
  const ctx = useContext(NotificationContext);
  if (!ctx) {
    throw new Error("useNotifications must be used within a NotificationProvider");
  }
  return ctx;
}
