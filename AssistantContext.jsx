import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "./AuthContext";
import {
  clearAssistantHistory,
  deleteAssistantHistoryItem,
  getAssistantHistory,
  getDatasets,
} from "./datasetService";

const AssistantContext = createContext(null);

export function AssistantProvider({ children }) {
  const { isAuthenticated } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const [isOpen, setIsOpen] = useState(false);
  const [historyOpen, setHistoryOpen] = useState(false);
  const [activeTab, setActiveTab] = useState("chat"); // "chat" | "history"
  const [drawerSide, setDrawerSide] = useState("right"); // "left" | "right"

  const [datasets, setDatasets] = useState([]);
  const [datasetsLoaded, setDatasetsLoaded] = useState(false);
  const [activeDatasetId, setActiveDatasetId] = useState(() => {
    try {
      return localStorage.getItem("genbi_assistant_dataset") || "";
    } catch {
      return "";
    }
  });

  const [currency, setCurrencyState] = useState(() => {
    try {
      const saved = localStorage.getItem("genbi_currency");
      if (saved === "USD" || saved === "INR") return saved;
    } catch {
      // ignore
    }
    return "USD";
  });

  const [historyItems, setHistoryItems] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [openedEntryRequest, setOpenedEntryRequest] = useState(null);

  const setCurrency = useCallback((nextCurr) => {
    const normalized = nextCurr === "INR" ? "INR" : "USD";
    setCurrencyState(normalized);
    try {
      localStorage.setItem("genbi_currency", normalized);
    } catch {
      // ignore
    }
  }, []);

  const refreshDatasets = useCallback(async () => {
    if (!isAuthenticated) {
      setDatasets([]);
      setDatasetsLoaded(false);
      return [];
    }
    try {
      const list = await getDatasets();
      const items = Array.isArray(list) ? list : [];
      setDatasets(items);
      setDatasetsLoaded(true);
      setActiveDatasetId((prev) => {
        if (prev && items.some((d) => String(d.id) === String(prev))) {
          return prev;
        }
        return items.length > 0 ? String(items[0].id) : "";
      });
      return items;
    } catch {
      setDatasetsLoaded(true);
      return [];
    }
  }, [isAuthenticated]);

  const refreshHistory = useCallback(
    async ({ datasetId = null, search = "" } = {}) => {
      if (!isAuthenticated) {
        setHistoryItems([]);
        return [];
      }
      setHistoryLoading(true);
      try {
        const items = await getAssistantHistory({ datasetId, search, limit: 150 });
        const list = Array.isArray(items) ? items : [];
        if (!datasetId && !search) {
          setHistoryItems(list);
        }
        return list;
      } catch {
        return [];
      } finally {
        setHistoryLoading(false);
      }
    },
    [isAuthenticated]
  );

  // Keep active dataset aligned with current dataset route when on /datasets/:id/...
  useEffect(() => {
    const match = location.pathname.match(/^\/datasets\/(\d+)/);
    if (match && match[1]) {
      setActiveDatasetId(match[1]);
    }
  }, [location.pathname]);

  useEffect(() => {
    if (activeDatasetId) {
      try {
        localStorage.setItem("genbi_assistant_dataset", String(activeDatasetId));
      } catch {
        // ignore
      }
    }
  }, [activeDatasetId]);

  useEffect(() => {
    if (isAuthenticated) {
      refreshDatasets();
      refreshHistory();
    } else {
      setDatasets([]);
      setHistoryItems([]);
      setDatasetsLoaded(false);
    }
  }, [isAuthenticated, refreshDatasets, refreshHistory]);

  const openAssistant = useCallback(
    ({ datasetId = null, tab = "chat", side = "right" } = {}) => {
      if (datasetId) {
        setActiveDatasetId(String(datasetId));
      } else {
        const match = location.pathname.match(/^\/datasets\/(\d+)/);
        if (match && match[1]) {
          setActiveDatasetId(match[1]);
        }
      }
      setDrawerSide(side === "left" ? "left" : "right");
      setActiveTab(tab);
      setHistoryOpen(false);
      setIsOpen(true);
      if (isAuthenticated) {
        refreshDatasets();
        refreshHistory();
      }
    },
    [isAuthenticated, location.pathname, refreshDatasets, refreshHistory]
  );

  const closeAssistant = useCallback(() => {
    setIsOpen(false);
  }, []);

  const openHistory = useCallback(() => {
    setHistoryOpen(true);
    if (isAuthenticated) {
      refreshHistory();
    }
  }, [isAuthenticated, refreshHistory]);

  const closeHistory = useCallback(() => {
    setHistoryOpen(false);
  }, []);

  const openHistoryEntry = useCallback(
    (item) => {
      if (!item) return;
      setHistoryOpen(false);

      if (item.entry_type === "dataset_search") {
        navigate(`/datasets/${item.dataset_id}/view?search=${encodeURIComponent(item.question)}`);
        return;
      }

      // Reopen saved AI question + answer in the Assistant panel WITHOUT navigating away from the current page
      if (item.dataset_id) {
        setActiveDatasetId(String(item.dataset_id));
      }
      setOpenedEntryRequest({
        ...item,
        _openedAt: Date.now(),
      });
      setDrawerSide("right");
      setActiveTab("chat");
      setIsOpen(true);
    },
    [navigate]
  );

  const removeHistoryEntry = useCallback(async (historyId) => {
    try {
      await deleteAssistantHistoryItem(historyId);
      setHistoryItems((prev) => prev.filter((item) => item.id !== historyId));
    } catch {
      // ignore
    }
  }, []);

  const clearAllHistory = useCallback(async (datasetId = null) => {
    try {
      await clearAssistantHistory(datasetId);
      if (datasetId) {
        setHistoryItems((prev) => prev.filter((item) => String(item.dataset_id) !== String(datasetId)));
      } else {
        setHistoryItems([]);
      }
    } catch {
      // ignore
    }
  }, []);

  return (
    <AssistantContext.Provider
      value={{
        isOpen,
        historyOpen,
        activeTab,
        setActiveTab,
        drawerSide,
        setDrawerSide,
        datasets,
        datasetsLoaded,
        activeDatasetId,
        setActiveDatasetId,
        currency,
        setCurrency,
        historyItems,
        historyLoading,
        openedEntryRequest,
        refreshDatasets,
        refreshHistory,
        openAssistant,
        closeAssistant,
        openHistory,
        closeHistory,
        openHistoryEntry,
        removeHistoryEntry,
        clearAllHistory,
      }}
    >
      {children}
    </AssistantContext.Provider>
  );
}

export function useAssistant() {
  const ctx = useContext(AssistantContext);
  if (!ctx) {
    throw new Error("useAssistant must be used within an AssistantProvider");
  }
  return ctx;
}
