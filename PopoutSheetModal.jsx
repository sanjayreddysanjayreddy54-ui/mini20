import React, { useEffect, useRef } from "react";
import { useAssistant } from "./AssistantContext";
import { useAuth } from "./AuthContext";

/**
 * Shared popout container that always docks on the left side when the AI Assistant
 * is open on the right, keeping the AI panel completely uncovered and interactive
 * so the user can ask questions while viewing any popout option.
 */
export function PopoutSheetModal({
  isOpen,
  onClose,
  datasetId = null,
  maxWidth = "max-w-5xl",
  autoOpenAssistant = true,
  children,
}) {
  const { isOpen: assistantOpen, openAssistant } = useAssistant();
  const { isAuthenticated } = useAuth();
  const wasOpenRef = useRef(false);

  useEffect(() => {
    if (isOpen && !wasOpenRef.current) {
      wasOpenRef.current = true;
      const isDesktop = typeof window === "undefined" || window.innerWidth >= 768;
      if (autoOpenAssistant && isAuthenticated && isDesktop && !assistantOpen) {
        openAssistant({ datasetId: datasetId || null, tab: "chat", side: "right" });
      }
    } else if (!isOpen) {
      wasOpenRef.current = false;
    }
  }, [isOpen, autoOpenAssistant, isAuthenticated, assistantOpen, datasetId, openAssistant]);

  if (!isOpen) return null;

  return (
    <div
      className={`fixed top-16 bottom-0 left-0 z-30 flex items-stretch md:items-center justify-start p-3 sm:p-5 ${
        assistantOpen
          ? "right-0 md:right-[390px] lg:right-[440px] xl:right-[470px]"
          : "right-0"
      }`}
    >
      {/* Backdrop limited to the left-side area so the right-side AI Assistant remains bright & interactive */}
      <div
        className="absolute inset-0 bg-slate-900/35 backdrop-blur-[1px]"
        onClick={onClose}
      />

      <div
        className={`relative z-10 w-full ${maxWidth} max-h-full bg-white rounded-2xl border border-slate-200 shadow-2xl flex flex-col overflow-hidden`}
      >
        {children}
      </div>
    </div>
  );
}

export default PopoutSheetModal;
