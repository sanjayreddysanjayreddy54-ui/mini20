import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  Bot,
  Clock,
  Database,
  Globe,
  History,
  MessageSquare,
  Mic,
  MicOff,
  Search,
  Send,
  Sparkles,
  Square,
  Trash2,
  UploadCloud,
  User,
  Volume2,
  VolumeX,
  X,
} from "lucide-react";
import {
  askDatasetQuestion,
  getAssistantStatus,
  synthesizeAssistantAudio,
} from "./datasetService";
import { useLanguage } from "./LanguageContext";
import { useAuth } from "./AuthContext";
import { useAssistant } from "./AssistantContext";

const SPEECH_LOCALES = {
  en: "en-IN",
  hi: "hi-IN",
  kn: "kn-IN",
  ta: "ta-IN",
  te: "te-IN",
  mr: "mr-IN",
};

const VOICE_NAME_HINTS = {
  en: ["english", "india"],
  hi: ["hindi", "हिन्दी"],
  kn: ["kannada", "ಕನ್ನಡ"],
  ta: ["tamil", "தமிழ்"],
  te: ["telugu", "తెలుగు"],
  mr: ["marathi", "मराठी"],
};

const CHAT_UI_TEXT = {
  en: {
    subtitle: "Plain-Language AI Assistant",
    welcome: "Ask anything in simple words — about your dataset or business solutions:",
    tip1: "Explain this dataset for a non-technical user",
    tip2: "Which region is weakest and how should we fix it?",
    tip3: "Help me summarize key findings for my manager.",
    placeholder: "Ask a question about this dataset...",
    send: "Send",
    thinking: "Thinking...",
    translating: "Converting chat replies...",
    listening: "Listening",
    speakNow: "Speak your question",
    listen: "Listen",
    stop: "Stop",
    readAll: "Read Chat",
  },
  hi: {
    subtitle: "वॉइस और मल्टी-टास्क AI",
    welcome: "कोई भी प्रश्न पूछें (वॉइस और 6 भाषाओं में उपलब्ध):",
    tip1: "इस डेटासेट को सरल भाषा में समझाएं, KPI और समाधान दें",
    tip2: "शीर्ष श्रेणी, खाली मान, चार्ट और भविष्य का ट्रेंड बताएं",
    tip3: "बोलने के लिए माइक दबाएं और AI का उत्तर आवाज़ में सुनें।",
    placeholder: "इस डेटासेट के बारे में प्रश्न पूछें...",
    send: "भेजें",
    thinking: "सोच रहा है...",
    translating: "चैट भाषा बदल रही है...",
    listening: "सुन रहा है",
    speakNow: "अपना प्रश्न बोलें",
    listen: "सुनें",
    stop: "रोकें",
    readAll: "पूरी चैट सुनें",
  },
  kn: {
    subtitle: "ಧ್ವನಿ ಮತ್ತು ಮಲ್ಟಿ-ಟಾಸ್ಕ್ AI",
    welcome: "ಯಾವುದೇ ಪ್ರಶ್ನೆ ಕೇಳಿ (ಧ್ವನಿ ಮತ್ತು 6 ಭಾಷೆಗಳು ಲಭ್ಯ):",
    tip1: "ಈ ಡೇಟಾಸೆಟ್ ವಿವರಿಸಿ, KPI ಮತ್ತು ಪರಿಹಾರಗಳನ್ನು ನೀಡಿ",
    tip2: "ಅಗ್ರ ವರ್ಗ, ಖಾಲಿ ಮೌಲ್ಯಗಳು, ಚಾರ್ಟ್ ಮತ್ತು ಮುನ್ಸೂಚನೆ ತೋರಿಸಿ",
    tip3: "ಮಾತನಾಡಲು ಮೈಕ್ ಒತ್ತಿ ಮತ್ತು AI ಉತ್ತರವನ್ನು ಧ್ವನಿಯಲ್ಲಿ ಕೇಳಿ.",
    placeholder: "ಈ ಡೇಟಾಸೆಟ್ ಬಗ್ಗೆ ಪ್ರಶ್ನೆ ಕೇಳಿ...",
    send: "ಕಳುಹಿಸಿ",
    thinking: "ಆಲೋಚಿಸುತ್ತಿದೆ...",
    translating: "ಚಾಟ್ ಭಾಷೆ ಬದಲಾಯಿಸಲಾಗುತ್ತಿದೆ...",
    listening: "ಕೇಳುತ್ತಿದೆ",
    speakNow: "ನಿಮ್ಮ ಪ್ರಶ್ನೆಯನ್ನು ಹೇಳಿ",
    listen: "ಕೇಳಿ",
    stop: "ನಿಲ್ಲಿಸಿ",
    readAll: "ಸಂಪೂರ್ಣ ಚಾಟ್ ಕೇಳಿ",
  },
  ta: {
    subtitle: "குரல் & பல-பணி AI",
    welcome: "எந்த கேள்வியையும் கேளுங்கள் (குரல் & 6 மொழிகள்):",
    tip1: "இந்த தரவுத்தொகுப்பை விளக்கி, KPI மற்றும் தீர்வுகளைத் தரவும்",
    tip2: "சிறந்த வகை, விடுபட்ட மதிப்புகள், விளக்கப்படம் காட்டுக",
    tip3: "பேச மைக்கை அழுத்தவும், AI பதிலை குரலில் கேட்கவும்.",
    placeholder: "இந்த தரவுத்தொகுப்பு பற்றி கேள்வி கேளுங்கள்...",
    send: "அனுப்பு",
    thinking: "சிந்திக்கிறது...",
    translating: "உரையாடல் மொழி மாற்றப்படுகிறது...",
    listening: "கேட்கிறது",
    speakNow: "உங்கள் கேள்வியைச் சொல்லுங்கள்",
    listen: "கேள்",
    stop: "நிறுத்து",
    readAll: "முழு உரையாடலைக் கேள்",
  },
  te: {
    subtitle: "వాయిస్ & మల్టీ-టాస్క్ AI",
    welcome: "ఏదైనా ప్రశ్న అడగండి (వాయిస్ & 6 భాషలు అందుబాటులో):",
    tip1: "ఈ డేటాసెట్ వివరించి, KPIలు మరియు పరిష్కారాలు ఇవ్వండి",
    tip2: "అగ్ర వర్గం, ఖాళీ విలువలు, చార్ట్‌లు చూపించండి",
    tip3: "మాట్లాడటానికి మైక్ నొక్కండి మరియు AI సమాధానాన్ని వినండి.",
    placeholder: "ఈ డేటాసెట్ గురించి ప్రశ్న అడగండి...",
    send: "పంపండి",
    thinking: "ఆలోచిస్తోంది...",
    translating: "చాట్ భాష మారుస్తోంది...",
    listening: "వింటోంది",
    speakNow: "మీ ప్రశ్న చెప్పండి",
    listen: "వినండి",
    stop: "ఆపు",
    readAll: "చాట్ మొత్తం వినండి",
  },
  mr: {
    subtitle: "व्हॉइस आणि मल्टी-टास्क AI",
    welcome: "कोणताही प्रश्न विचारा (व्हॉइस आणि 6 भाषा उपलब्ध):",
    tip1: "हा डेटासेट सोप्या भाषेत समजावून KPI आणि उपाय सांगा",
    tip2: "सर्वोत्तम वर्ग, गहाळ मूल्ये, चार्ट आणि अंदाज दाखवा",
    tip3: "बोलण्यासाठी माइक दाबा आणि AI उत्तर आवाजात ऐका.",
    placeholder: "या डेटासेटबद्दल प्रश्न विचारा...",
    send: "पाठवा",
    thinking: "विचार करत आहे...",
    translating: "चॅट भाषा बदलत आहे...",
    listening: "ऐकत आहे",
    speakNow: "तुमचा प्रश्न बोला",
    listen: "ऐका",
    stop: "थांबवा",
    readAll: "संपूर्ण चॅट ऐका",
  },
};

function splitSpeechChunks(rawText, maxLen = 150) {
  const clean = String(rawText || "")
    .replace(/[📌📊📈✨🛡️📉🔮💡•*_`#]+/g, " ")
    .replace(/\s+/g, " ")
    .trim();

  if (!clean) return [];

  const parts = clean.split(/(?<=[.!?।\n])\s+|(?<=[:,;])\s+/);
  const chunks = [];
  let current = "";

  for (const part of parts) {
    const p = part.trim();
    if (!p) continue;
    if (p.length > maxLen) {
      for (const word of p.split(" ")) {
        if (!current) current = word;
        else if (current.length + 1 + word.length <= maxLen) current += " " + word;
        else {
          chunks.push(current);
          current = word;
        }
      }
      if (current) {
        chunks.push(current);
        current = "";
      }
    } else if (!current) {
      current = p;
    } else if (current.length + 1 + p.length <= maxLen) {
      current += " " + p;
    } else {
      chunks.push(current);
      current = p;
    }
  }
  if (current) chunks.push(current);
  return chunks;
}

export function DatasetAssistantPanel({
  datasetId: propDatasetId,
  isOpen: propIsOpen,
  onClose: propOnClose,
  currency: propCurrency,
  onCurrencyChange: propOnCurrencyChange,
}) {
  const { language, languages, t } = useLanguage();
  const { isAuthenticated } = useAuth();
  const assistant = useAssistant();

  const isOpen = propIsOpen !== undefined ? propIsOpen : assistant.isOpen;
  const datasetId = propDatasetId || assistant.activeDatasetId;
  const chatCurrency = propCurrency || assistant.currency;
  const {
    activeTab,
    setActiveTab,
    drawerSide,
    datasets,
    datasetsLoaded,
    setActiveDatasetId,
    setCurrency,
    historyItems,
    historyLoading,
    openedEntryRequest,
    refreshHistory,
    openHistoryEntry,
    removeHistoryEntry,
    clearAllHistory,
    closeAssistant,
  } = assistant;

  const [chatLanguage, setChatLanguage] = useState(language || "en");
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [historyFilter, setHistoryFilter] = useState("");
  const [asking, setAsking] = useState(false);
  const [convertingLang, setConvertingLang] = useState(false);
  const [listening, setListening] = useState(false);
  const [autoSpeak, setAutoSpeak] = useState(true);
  const [speakingIdx, setSpeakingIdx] = useState(null);
  const [availableVoices, setAvailableVoices] = useState([]);
  const [geminiConfigured, setGeminiConfigured] = useState(null);
  const [error, setError] = useState(null);

  const recognitionRef = useRef(null);
  const audioRef = useRef(null);
  const audioUrlRef = useRef(null);
  const speechSessionRef = useRef(0);
  const prevGlobalLangRef = useRef(language || "en");
  const prevExternalCurrencyRef = useRef(chatCurrency);
  const lastOpenedRequestRef = useRef(null);
  const pendingLangSyncRef = useRef(false);

  const ui = CHAT_UI_TEXT[chatLanguage] || CHAT_UI_TEXT.en;

  const filteredHistory = useMemo(() => {
    const q = historyFilter.trim().toLowerCase();
    if (!q) return historyItems;
    return historyItems.filter((item) => {
      const hay = `${item.question || ""} ${item.answer || ""} ${item.dataset_name || ""}`.toLowerCase();
      return hay.includes(q);
    });
  }, [historyFilter, historyItems]);

  // When a saved History item is clicked, open its saved Question & Full Answer in the chat panel
  useEffect(() => {
    if (!openedEntryRequest || openedEntryRequest._openedAt === lastOpenedRequestRef.current) {
      return;
    }
    lastOpenedRequestRef.current = openedEntryRequest._openedAt;
    setError(null);
    setMessages([
      {
        role: "user",
        text: openedEntryRequest.question,
      },
      {
        role: "assistant",
        text: openedEntryRequest.answer,
        provider: "history",
        language: chatLanguage,
        currency: chatCurrency,
        createdAt: openedEntryRequest.created_at,
      },
    ]);
  }, [openedEntryRequest, chatLanguage, chatCurrency]);

  useEffect(() => {
    if (!isOpen) return;
    let active = true;
    getAssistantStatus()
      .then((res) => {
        if (active) setGeminiConfigured(Boolean(res?.gemini_configured));
      })
      .catch(() => {
        if (active) setGeminiConfigured(false);
      });
    return () => {
      active = false;
    };
  }, [isOpen]);

  useEffect(() => {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
    const loadVoices = () => {
      try {
        const list = window.speechSynthesis.getVoices() || [];
        if (list.length > 0) setAvailableVoices(list);
      } catch {
        // ignore
      }
    };
    loadVoices();
    window.speechSynthesis.onvoiceschanged = loadVoices;
    return () => {
      window.speechSynthesis.onvoiceschanged = null;
    };
  }, []);

  const stopSpeaking = useCallback(() => {
    speechSessionRef.current += 1;

    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      try {
        window.speechSynthesis.cancel();
      } catch {
        // ignore
      }
    }

    if (audioRef.current) {
      try {
        audioRef.current.pause();
        audioRef.current.src = "";
      } catch {
        // ignore
      }
      audioRef.current = null;
    }

    if (audioUrlRef.current) {
      URL.revokeObjectURL(audioUrlRef.current);
      audioUrlRef.current = null;
    }

    setSpeakingIdx(null);
  }, []);

  const speakWithBrowserChunks = useCallback(
    (chunks, locale, matchedVoice, sessionId, onDone) => {
      if (typeof window === "undefined" || !("speechSynthesis" in window)) {
        onDone();
        return;
      }

      let idx = 0;
      const speakNext = () => {
        if (speechSessionRef.current !== sessionId || idx >= chunks.length) {
          if (speechSessionRef.current === sessionId) onDone();
          return;
        }
        const utterance = new SpeechSynthesisUtterance(chunks[idx]);
        utterance.lang = matchedVoice ? matchedVoice.lang : locale;
        if (matchedVoice) utterance.voice = matchedVoice;
        utterance.rate = 1.0;

        utterance.onend = () => {
          idx += 1;
          speakNext();
        };
        utterance.onerror = () => {
          idx += 1;
          speakNext();
        };

        try {
          window.speechSynthesis.speak(utterance);
        } catch {
          onDone();
        }
      };

      speakNext();
    },
    []
  );

  const speakAnswer = useCallback(
    async (rawText, langCode, idx) => {
      if (!rawText) return;
      stopSpeaking();

      const sessionId = speechSessionRef.current;
      const code = (langCode || "en").toLowerCase();
      const locale = SPEECH_LOCALES[code] || "en-IN";
      const chunks = splitSpeechChunks(rawText, 150);
      if (chunks.length === 0) return;

      setSpeakingIdx(idx);

      const voices =
        availableVoices.length > 0
          ? availableVoices
          : typeof window !== "undefined" && "speechSynthesis" in window
          ? window.speechSynthesis.getVoices() || []
          : [];

      const hints = VOICE_NAME_HINTS[code] || [];
      const matchedVoice =
        voices.find((v) => v.lang.toLowerCase() === locale.toLowerCase()) ||
        voices.find((v) => v.lang.toLowerCase().startsWith(code)) ||
        voices.find((v) => hints.some((h) => v.name.toLowerCase().includes(h)));

      // For regional Indian languages without an installed OS voice, use backend MP3 TTS so it reads 100% of the message cleanly
      if (!matchedVoice || code !== "en") {
        try {
          const audioBlob = await synthesizeAssistantAudio(rawText, code);
          if (speechSessionRef.current !== sessionId) return;
          const url = URL.createObjectURL(audioBlob);
          audioUrlRef.current = url;
          const audio = new Audio(url);
          audioRef.current = audio;
          audio.onended = () => {
            if (speechSessionRef.current === sessionId) stopSpeaking();
          };
          audio.onerror = () => {
            if (speechSessionRef.current === sessionId) {
              speakWithBrowserChunks(chunks, locale, matchedVoice, sessionId, stopSpeaking);
            }
          };
          await audio.play();
          return;
        } catch {
          if (speechSessionRef.current !== sessionId) return;
          // Fall back to chunked browser SpeechSynthesis
        }
      }

      speakWithBrowserChunks(chunks, locale, matchedVoice, sessionId, () => {
        if (speechSessionRef.current === sessionId) setSpeakingIdx(null);
      });
    },
    [availableVoices, speakWithBrowserChunks, stopSpeaking]
  );

  const handleReadEntireChat = () => {
    if (speakingIdx === "all") {
      stopSpeaking();
      return;
    }
    const aiMessages = messages
      .filter((m) => m.role === "assistant" && m.text)
      .map((m) => m.text);
    if (aiMessages.length === 0) return;
    speakAnswer(aiMessages.join(". "), chatLanguage, "all");
  };

  useEffect(() => {
    return () => {
      stopSpeaking();
      if (recognitionRef.current) {
        try {
          recognitionRef.current.stop();
        } catch {
          // ignore
        }
      }
    };
  }, [stopSpeaking]);

  const refreshConversationForSettings = useCallback(
    async (nextLang, nextCurr, { autoSpeakLatest = true } = {}) => {
      if (!datasetId) return;
      const userQuestions = messages.filter((m) => m.role === "user").map((m) => m.text);
      if (userQuestions.length === 0) return;

      setConvertingLang(true);
      setError(null);
      try {
        const updatedMessages = [];
        for (const qText of userQuestions) {
          updatedMessages.push({ role: "user", text: qText });
          const data = await askDatasetQuestion(datasetId, qText, nextLang, nextCurr);
          updatedMessages.push({
            role: "assistant",
            text: data.answer || "No answer returned.",
            provider: data.provider || "rule_based",
            language: nextLang,
            currency: nextCurr,
          });
        }
        setMessages(updatedMessages);
        refreshHistory();

        const lastAssistantIdx = updatedMessages.length - 1;
        if (autoSpeakLatest && autoSpeak && updatedMessages[lastAssistantIdx]?.role === "assistant") {
          speakAnswer(updatedMessages[lastAssistantIdx].text, nextLang, lastAssistantIdx);
        }
      } catch {
        setError("Could not update chat messages for the selected settings.");
      } finally {
        setConvertingLang(false);
      }
    },
    [autoSpeak, datasetId, messages, refreshHistory, speakAnswer]
  );

  const handleChatLanguageChange = async (nextLang) => {
    setChatLanguage(nextLang);
    stopSpeaking();
    if (!isOpen) {
      if (messages.length > 0) {
        pendingLangSyncRef.current = true;
      }
      return;
    }
    pendingLangSyncRef.current = false;
    await refreshConversationForSettings(nextLang, chatCurrency, { autoSpeakLatest: false });
  };

  const handleChatCurrencyChange = async (nextCurr) => {
    if (nextCurr === chatCurrency) return;
    setCurrency(nextCurr);
    if (propOnCurrencyChange) {
      propOnCurrencyChange(nextCurr);
    }
    stopSpeaking();
    if (isOpen) {
      await refreshConversationForSettings(chatLanguage, nextCurr, { autoSpeakLatest: false });
    }
  };

  useEffect(() => {
    const nextLang = language || "en";
    if (prevGlobalLangRef.current !== nextLang) {
      prevGlobalLangRef.current = nextLang;
      stopSpeaking();
      setChatLanguage(nextLang);
      if (isOpen && messages.length > 0) {
        pendingLangSyncRef.current = false;
        refreshConversationForSettings(nextLang, chatCurrency, { autoSpeakLatest: false });
      } else if (messages.length > 0) {
        pendingLangSyncRef.current = true;
      }
    }
  }, [language, isOpen, messages.length, chatCurrency, refreshConversationForSettings, stopSpeaking]);

  useEffect(() => {
    if (isOpen && pendingLangSyncRef.current && messages.length > 0) {
      pendingLangSyncRef.current = false;
      refreshConversationForSettings(chatLanguage, chatCurrency, { autoSpeakLatest: false });
    }
  }, [isOpen, messages.length, chatLanguage, chatCurrency, refreshConversationForSettings]);

  useEffect(() => {
    if (propCurrency && propCurrency !== prevExternalCurrencyRef.current) {
      prevExternalCurrencyRef.current = propCurrency;
      setCurrency(propCurrency);
      refreshConversationForSettings(chatLanguage, propCurrency, { autoSpeakLatest: false });
    }
  }, [propCurrency, chatLanguage, refreshConversationForSettings, setCurrency]);

  if (!isOpen) return null;

  const handleToggleMic = () => {
    setError(null);
    stopSpeaking();

    if (listening && recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {
        // ignore
      }
      setListening(false);
      return;
    }

    const SpeechRecognition =
      window.SpeechRecognition || window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
      setError("Voice input is not supported in this browser. Please use Chrome or Edge.");
      return;
    }

    try {
      const recognition = new SpeechRecognition();
      recognition.lang = SPEECH_LOCALES[chatLanguage] || "en-IN";
      recognition.interimResults = false;
      recognition.maxAlternatives = 1;

      recognition.onstart = () => {
        setListening(true);
      };

      recognition.onresult = (event) => {
        const transcript = event.results?.[0]?.[0]?.transcript || "";
        if (transcript.trim()) {
          setQuestion((prev) =>
            prev.trim() ? `${prev.trim()} ${transcript.trim()}` : transcript.trim()
          );
        }
      };

      recognition.onerror = (event) => {
        setListening(false);
        if (event.error === "not-allowed") {
          setError("Microphone permission denied. Please allow mic access in your browser.");
        } else if (event.error !== "aborted") {
          setError("Could not capture voice input. Please try speaking again.");
        }
      };

      recognition.onend = () => {
        setListening(false);
      };

      recognitionRef.current = recognition;
      recognition.start();
    } catch {
      setListening(false);
      setError("Unable to start voice recognition.");
    }
  };

  const handleAsk = async (e) => {
    e.preventDefault();
    const trimmed = question.trim();
    if (!trimmed || asking || convertingLang) return;

    stopSpeaking();

    if (listening && recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {
        // ignore
      }
      setListening(false);
    }

    if (!isAuthenticated) {
      setError("Please sign in first to analyze datasets with the AI Assistant.");
      return;
    }
    if (!datasetId) {
      setError("Please select or upload a dataset first.");
      return;
    }

    setError(null);
    setAsking(true);
    setActiveTab("chat");
    const nextAssistantIndex = messages.length + 1;
    setMessages((prev) => [...prev, { role: "user", text: trimmed }]);
    setQuestion("");

    try {
      const data = await askDatasetQuestion(datasetId, trimmed, chatLanguage, chatCurrency);
      const answerText = data.answer || "No answer returned.";
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: answerText,
          provider: data.provider || "rule_based",
          language: chatLanguage,
          currency: chatCurrency,
        },
      ]);
      refreshHistory();

      if (autoSpeak) {
        speakAnswer(answerText, chatLanguage, nextAssistantIndex);
      }
    } catch (err) {
      setError(
        err?.response?.data?.detail ||
          "Failed to get an answer from the AI assistant. Please try again."
      );
    } finally {
      setAsking(false);
    }
  };

  const handleClose = () => {
    stopSpeaking();
    if (propOnClose) propOnClose();
    else closeAssistant();
  };

  const hasAssistantMessages = messages.some((m) => m.role === "assistant");

  const isLeft = drawerSide === "left";

  return (
    <aside
      className={`fixed top-16 bottom-0 right-0 z-40 w-full bg-white flex flex-col shrink-0 shadow-xl md:shadow-sm md:static md:inset-auto md:z-20 md:w-[390px] lg:w-[440px] xl:w-[470px] md:sticky md:top-16 md:h-[calc(100vh-4rem)] border-t md:border-t-0 ${
        isLeft ? "md:order-first md:border-r border-slate-200" : "md:border-l border-slate-200"
      }`}
    >
        {/* Drawer Header */}
        <div className="px-4 py-3 border-b border-slate-200 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="relative w-9 h-9 rounded-2xl bg-gradient-to-br from-indigo-600 via-brand-600 to-purple-600 text-white flex items-center justify-center shrink-0 shadow-lg shadow-brand-500/30 ring-2 ring-brand-500/20">
              <Bot className="w-4 h-4" />
              <span className="absolute -top-1 -right-1 w-3.5 h-3.5 rounded-full bg-amber-400 text-slate-900 flex items-center justify-center shadow">
                <Sparkles className="w-2 h-2" />
              </span>
            </div>
            <div className="min-w-0">
              <h3 className="text-sm font-bold text-slate-900 truncate flex items-center gap-1.5">
                {t("aiAssistant")}
              </h3>
              <p className="text-[11px] text-slate-500 flex items-center gap-1">
                <Sparkles className="w-3 h-3 text-brand-600" />
                {geminiConfigured ? "Powered by Google Gemini" : ui.subtitle}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-1.5 shrink-0">
            {/* Read Entire Chat Button */}
            {hasAssistantMessages && (
              <button
                type="button"
                onClick={handleReadEntireChat}
                title={speakingIdx === "all" ? ui.stop : ui.readAll}
                className={`inline-flex items-center gap-1 px-2 py-1 rounded-lg text-[10px] font-bold border transition-colors ${
                  speakingIdx === "all"
                    ? "bg-rose-50 text-rose-600 border-rose-200"
                    : "bg-slate-50 text-slate-700 border-slate-200 hover:text-brand-600"
                }`}
              >
                {speakingIdx === "all" ? (
                  <>
                    <Square className="w-2.5 h-2.5 fill-current" />
                    {ui.stop}
                  </>
                ) : (
                  <>
                    <Volume2 className="w-3 h-3" />
                    {ui.readAll}
                  </>
                )}
              </button>
            )}

            {/* Auto-Speak AI Voice Reply Toggle */}
            <button
              type="button"
              onClick={() => {
                if (autoSpeak) stopSpeaking();
                setAutoSpeak((prev) => !prev);
              }}
              title={autoSpeak ? "Mute AI voice reply" : "Enable AI voice reply"}
              className={`p-1.5 rounded-lg border transition-colors ${
                autoSpeak
                  ? "bg-brand-50 text-brand-600 border-brand-200"
                  : "bg-slate-50 text-slate-400 border-slate-200 hover:text-slate-600"
              }`}
            >
              {autoSpeak ? <Volume2 className="w-3.5 h-3.5" /> : <VolumeX className="w-3.5 h-3.5" />}
            </button>

            {/* Chat Currency Switch (Rupees INR / Dollars USD) beside Language */}
            <div
              className="inline-flex items-center p-0.5 rounded-lg border border-slate-200 bg-slate-50"
              role="group"
              aria-label="Chat Currency Conversion"
              title="Convert monetary metrics between Dollars (USD) and Rupees (INR)"
            >
              <button
                type="button"
                onClick={() => handleChatCurrencyChange("USD")}
                disabled={convertingLang || asking}
                className={`px-1.5 py-0.5 text-[10px] font-bold rounded-md transition-colors ${
                  chatCurrency === "USD"
                    ? "bg-brand-600 text-white shadow-sm"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                $ USD
              </button>
              <button
                type="button"
                onClick={() => handleChatCurrencyChange("INR")}
                disabled={convertingLang || asking}
                className={`px-1.5 py-0.5 text-[10px] font-bold rounded-md transition-colors ${
                  chatCurrency === "INR"
                    ? "bg-brand-600 text-white shadow-sm"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                ₹ INR
              </button>
            </div>

            {/* Chat Conversation Language Selector */}
            <div className="inline-flex items-center gap-1 px-2 py-1 rounded-lg border border-slate-200 bg-slate-50 text-slate-700">
              <Globe className="w-3 h-3 text-brand-600 shrink-0" />
              <select
                aria-label="Chat Language"
                value={chatLanguage}
                onChange={(e) => handleChatLanguageChange(e.target.value)}
                disabled={convertingLang || asking}
                className="bg-transparent text-[11px] font-semibold text-slate-700 focus:outline-none cursor-pointer"
                title="AI Chat Conversation Language"
              >
                {languages.map((lang) => (
                  <option key={lang.code} value={lang.code}>
                    {lang.native}
                  </option>
                ))}
              </select>
            </div>

            <button
              type="button"
              onClick={handleClose}
              className="p-1.5 rounded-lg text-slate-500 hover:text-slate-800 hover:bg-slate-100 transition-colors"
              title="Close AI Chat"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Same-Page Dataset Switcher & Chat/History Tabs */}
        <div className="px-4 py-2.5 border-b border-slate-200 bg-slate-50/80 space-y-2">
          {isAuthenticated && datasets.length > 0 && (
            <div className="flex items-center gap-2">
              <Database className="w-3.5 h-3.5 text-brand-600 shrink-0" />
              <select
                aria-label="Select Dataset for AI Assistant"
                value={datasetId || ""}
                onChange={(e) => {
                  setActiveDatasetId(e.target.value);
                  setMessages([]);
                  setError(null);
                  stopSpeaking();
                }}
                className="flex-1 min-w-0 px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white text-xs font-semibold text-slate-800 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
              >
                {datasets.map((ds) => (
                  <option key={ds.id} value={String(ds.id)}>
                    {ds.original_filename || ds.filename} ({ds.row_count.toLocaleString()} rows)
                  </option>
                ))}
              </select>
            </div>
          )}

          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={() => setActiveTab("chat")}
              className={`flex-1 inline-flex items-center justify-center gap-1.5 py-1.5 px-3 rounded-lg text-xs font-semibold transition-colors ${
                activeTab === "chat"
                  ? "bg-brand-600 text-white shadow-sm"
                  : "bg-white border border-slate-200 text-slate-600 hover:text-slate-900"
              }`}
            >
              <MessageSquare className="w-3.5 h-3.5" />
              Ask AI
            </button>
            <button
              type="button"
              onClick={() => {
                setActiveTab("history");
                refreshHistory();
              }}
              className={`flex-1 inline-flex items-center justify-center gap-1.5 py-1.5 px-3 rounded-lg text-xs font-semibold transition-colors ${
                activeTab === "history"
                  ? "bg-brand-600 text-white shadow-sm"
                  : "bg-white border border-slate-200 text-slate-600 hover:text-slate-900"
              }`}
            >
              <History className="w-3.5 h-3.5" />
              {t("history")} ({historyItems.length})
            </button>
          </div>
        </div>

        {/* Body: History View OR Chat Messages */}
        {activeTab === "history" ? (
          <div className="flex-1 overflow-y-auto p-4 space-y-3">
            <div className="flex items-center gap-2">
              <div className="relative flex-1">
                <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  value={historyFilter}
                  onChange={(e) => setHistoryFilter(e.target.value)}
                  placeholder="Search saved history..."
                  className="w-full pl-8 pr-2.5 py-1.5 text-xs rounded-lg border border-slate-200 bg-slate-50 focus:bg-white focus:outline-none"
                />
              </div>
              {historyItems.length > 0 && (
                <button
                  type="button"
                  onClick={() => clearAllHistory()}
                  className="px-2 py-1.5 rounded-lg border border-slate-200 text-[11px] font-semibold text-rose-600 hover:bg-rose-50"
                  title="Clear all history"
                >
                  Clear
                </button>
              )}
            </div>

            {!isAuthenticated ? (
              <div className="py-10 text-center text-xs text-slate-500">
                Sign in to view your saved history.
              </div>
            ) : historyLoading && historyItems.length === 0 ? (
              <div className="py-10 text-center text-xs text-slate-500">
                Loading history...
              </div>
            ) : filteredHistory.length === 0 ? (
              <div className="py-10 text-center space-y-1.5 text-xs text-slate-500">
                <History className="w-6 h-6 text-slate-300 mx-auto" />
                <p className="font-semibold text-slate-700">No saved searches yet</p>
                <p>Questions you ask are saved automatically here.</p>
              </div>
            ) : (
              filteredHistory.map((item) => (
                <div
                  key={item.id}
                  onClick={() => openHistoryEntry(item)}
                  className="p-3 rounded-xl border border-slate-200 bg-slate-50/70 hover:border-brand-400 hover:bg-white hover:shadow-sm transition-all cursor-pointer group"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0 flex-1">
                      <span className="inline-block text-[10px] font-bold px-1.5 py-0.5 rounded bg-white border border-slate-200 text-slate-600 mb-1">
                        {item.dataset_name}
                      </span>
                      <p className="text-xs font-bold text-slate-900 group-hover:text-brand-600 truncate">
                        {item.question}
                      </p>
                      <p className="text-[11px] text-slate-600 mt-1 line-clamp-2 whitespace-pre-line">
                        {item.answer}
                      </p>
                      <p className="text-[10px] text-slate-400 mt-1 flex items-center gap-1">
                        <Clock className="w-3 h-3" />
                        {new Date(item.created_at).toLocaleString()}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        removeHistoryEntry(item.id);
                      }}
                      className="p-1 rounded text-slate-400 hover:text-rose-600"
                      title="Delete item"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        ) : (
          <div className="flex-1 overflow-y-auto p-5 space-y-3">
            {!isAuthenticated ? (
              <div className="rounded-xl bg-slate-50 border border-slate-200 p-4 text-xs text-slate-600 space-y-3">
                <p className="font-semibold text-slate-800">
                  Sign in to ask AI questions about your uploaded datasets.
                </p>
                <Link
                  to="/login"
                  onClick={handleClose}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-brand-600 text-white font-semibold text-xs"
                >
                  {t("signIn")}
                </Link>
              </div>
            ) : datasetsLoaded && datasets.length === 0 && !datasetId ? (
              <div className="rounded-xl bg-slate-50 border border-slate-200 p-4 text-xs text-slate-600 space-y-3">
                <p className="font-semibold text-slate-800">
                  No uploaded datasets found yet.
                </p>
                <p className="text-slate-500">
                  Upload a CSV or Excel dataset first, then ask questions directly from any page.
                </p>
                <Link
                  to="/datasets"
                  onClick={handleClose}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-brand-600 text-white font-semibold text-xs"
                >
                  <UploadCloud className="w-3.5 h-3.5" />
                  {t("uploadDataset")}
                </Link>
              </div>
            ) : messages.length === 0 ? (
            <div className="rounded-xl bg-slate-50 border border-slate-200 p-4 text-xs text-slate-600 space-y-2">
              <p className="font-semibold text-slate-800">{ui.welcome}</p>
              <ul className="list-disc pl-4 space-y-1 text-slate-500">
                <li>&ldquo;{ui.tip1}&rdquo;</li>
                <li>&ldquo;{ui.tip2}&rdquo;</li>
                <li>{ui.tip3}</li>
              </ul>
              {geminiConfigured === false && (
                <p className="pt-1.5 border-t border-slate-200/80 text-[11px] text-amber-700">
                  Built-in Smart AI is active. To enable live Google Gemini for all open-ended prompts, add <code className="font-mono font-semibold">GEMINI_API_KEY</code> in <code className="font-mono font-semibold">.env</code> and restart the backend.
                </p>
              )}
            </div>
          ) : (
            messages.map((msg, idx) => {
              const isSpeakingThis = speakingIdx === idx;
              return (
                <div
                  key={idx}
                  className={`flex items-start gap-2.5 p-3 rounded-xl text-xs leading-relaxed ${
                    msg.role === "user"
                      ? "bg-brand-50/80 border border-brand-100 text-slate-800"
                      : "bg-slate-50 border border-slate-200/80 text-slate-700"
                  }`}
                >
                  <div
                    className={`w-6 h-6 rounded-lg flex items-center justify-center shrink-0 ${
                      msg.role === "user"
                        ? "bg-brand-600 text-white"
                        : "bg-slate-800 text-white"
                    }`}
                  >
                    {msg.role === "user" ? (
                      <User className="w-3.5 h-3.5" />
                    ) : (
                      <Bot className="w-3.5 h-3.5" />
                    )}
                  </div>
                  <div className="flex-1 pt-0.5 space-y-2">
                    <div className="whitespace-pre-wrap">{msg.text}</div>
                    {msg.role === "assistant" && (
                      <div className="flex items-center justify-between gap-2 pt-1">
                        <span className="inline-block text-[10px] font-semibold px-1.5 py-0.5 rounded bg-white border border-slate-200 text-slate-500">
                          {msg.provider === "gemini"
                            ? "Google Gemini"
                            : msg.provider === "history"
                            ? "Saved History"
                            : "GenBI Smart AI"}
                        </span>
                        <button
                          type="button"
                          onClick={() =>
                            isSpeakingThis
                              ? stopSpeaking()
                              : speakAnswer(msg.text, msg.language || chatLanguage, idx)
                          }
                          className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] font-semibold border transition-colors ${
                            isSpeakingThis
                              ? "bg-rose-50 text-rose-600 border-rose-200"
                              : "bg-white text-slate-600 border-slate-200 hover:text-brand-600"
                          }`}
                          title={isSpeakingThis ? ui.stop : ui.listen}
                        >
                          {isSpeakingThis ? (
                            <>
                              <Square className="w-2.5 h-2.5 fill-current" />
                              {ui.stop}
                            </>
                          ) : (
                            <>
                              <Volume2 className="w-3 h-3" />
                              {ui.listen}
                            </>
                          )}
                        </button>
                      </div>
                    )}
                  </div>
                </div>
              );
            })
          )}

          {(asking || convertingLang) && (
            <div className="flex items-center gap-2 text-xs text-slate-500 px-2 py-1">
              <div className="w-3.5 h-3.5 border-2 border-brand-600 border-t-transparent rounded-full animate-spin" />
              <span>{convertingLang ? ui.translating : ui.thinking}</span>
            </div>
          )}

          {listening && (
            <div className="flex items-center gap-2 text-xs text-rose-600 font-semibold px-2 py-1">
              <span className="w-2.5 h-2.5 rounded-full bg-rose-500 animate-ping" />
              <span>
                {ui.listening} ({SPEECH_LOCALES[chatLanguage] || "en-IN"})... {ui.speakNow}
              </span>
            </div>
          )}
          </div>
        )}

        {/* Error Message */}
        {error && (
          <div className="mx-5 mb-2 p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {/* Question Input Form with Mic Button */}
        <form onSubmit={handleAsk} className="p-4 border-t border-slate-200 bg-slate-50 flex items-center gap-2">
          <button
            type="button"
            onClick={handleToggleMic}
            disabled={asking || convertingLang}
            title={listening ? ui.stop : "Speak your question"}
            className={`p-2.5 rounded-xl border transition-all shrink-0 ${
              listening
                ? "bg-rose-600 text-white border-rose-600 shadow-md animate-pulse"
                : "bg-white text-slate-600 border-slate-200 hover:bg-slate-100 hover:text-brand-600"
            } disabled:opacity-50`}
          >
            {listening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
          </button>

          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder={ui.placeholder}
            disabled={asking || convertingLang}
            className="flex-1 px-3.5 py-2.5 text-xs sm:text-sm rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500 transition-all disabled:opacity-60"
          />

          <button
            type="submit"
            disabled={asking || convertingLang || !question.trim()}
            className="inline-flex items-center gap-1.5 px-3.5 py-2.5 text-xs sm:text-sm font-semibold rounded-xl text-white bg-brand-600 hover:bg-brand-700 shadow-sm transition-colors disabled:opacity-50 disabled:cursor-not-allowed shrink-0"
          >
            <Send className="w-3.5 h-3.5" />
            {ui.send}
          </button>
        </form>
      </aside>
  );
}

export default DatasetAssistantPanel;
