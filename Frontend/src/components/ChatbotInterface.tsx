import React, { useState, useCallback, useEffect } from "react";
import ChatWindow, { ChatMessage } from "./ChatWindow";
import ChatbotButton from "./ChatbotButton";
import {
  checkHealth,
  searchQuery,
  submitFeedback,
  HealthStatus,
} from "../services/api";
import { CMRTC_INFO } from "../data/cmrtcLinks";

const STORAGE_KEY = "cmrtc_mitra_chat_history_v1";

const makeId = () =>
  `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;

const buildWelcomeMessage = (): ChatMessage => ({
  id: "welcome",
  text: `Hello! I am **${CMRTC_INFO.assistantName}**, your **${CMRTC_INFO.name} (${CMRTC_INFO.shortName})** AI assistant.\n\nAsk me anything about admissions (EAPCET code: **${CMRTC_INFO.eapcetCode}**), courses, syllabus (R22/R25), placements, fees, hostel, transport, clubs, or campus events!`,
  sender: "bot",
  timestamp: new Date(),
});

interface ChatbotInterfaceProps {
  externalQuery?: { text: string; nonce: number } | null;
}

const ChatbotInterface: React.FC<ChatbotInterfaceProps> = ({
  externalQuery,
}) => {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([
    buildWelcomeMessage(),
  ]);
  const [hydrated, setHydrated] = useState(false);
  const [isTyping, setIsTyping] = useState(false);
  const [health, setHealth] = useState<HealthStatus | null>(null);

  // Restore persisted history on client mount
  useEffect(() => {
    try {
      const saved = window.localStorage.getItem(STORAGE_KEY);
      if (saved) {
        const parsed = JSON.parse(saved) as Array<
          Omit<ChatMessage, "timestamp"> & { timestamp: string }
        >;
        if (Array.isArray(parsed) && parsed.length > 0) {
          setMessages(
            parsed.map((m) => ({
              ...m,
              timestamp: new Date(m.timestamp),
            }))
          );
        }
      }
    } catch {
      // Ignore storage errors
    } finally {
      setHydrated(true);
    }
  }, []);

  // Persist history
  useEffect(() => {
    if (!hydrated) return;
    try {
      window.localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify(messages.slice(-40))
      );
    } catch {
      // Ignore storage quota errors
    }
  }, [messages, hydrated]);

  // Ctrl+K / Cmd+K toggles Mitra
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setIsOpen((prev) => !prev);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  // Health check
  useEffect(() => {
    let mounted = true;
    const pollHealth = async () => {
      const status = await checkHealth();
      if (mounted) setHealth(status);
    };
    pollHealth();
    return () => {
      mounted = false;
    };
  }, [isOpen]);

  const handleDirectResponse = useCallback(
    (
      query: string,
      directResponse?: string,
      actionButtons?: { label: string; url: string }[]
    ) => {
      const userMsg: ChatMessage = {
        id: makeId(),
        text: query,
        sender: "user",
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, userMsg]);

      if (directResponse) {
        const botMsg: ChatMessage = {
          id: makeId(),
          text: directResponse,
          sender: "bot",
          queryRef: query,
          timestamp: new Date(),
          buttons: actionButtons,
        };
        setMessages((prev) => [...prev, botMsg]);
      }
    },
    []
  );

  const handleQueryBackend = useCallback(async (query: string) => {
    const trimmed = query.trim();
    if (!trimmed) return;

    const userMsg: ChatMessage = {
      id: makeId(),
      text: trimmed,
      sender: "user",
      timestamp: new Date(),
    };
    setMessages((prev) => [...prev, userMsg]);
    setIsTyping(true);

    try {
      const lower = trimmed.toLowerCase();
      let quickButtons: { label: string; url: string }[] | undefined;

      if (lower.includes("attendance") || lower.includes("erp")) {
        quickButtons = [{ label: "Open BeeS ERP", url: CMRTC_INFO.erpPortal }];
      } else if (lower.includes("syllabus") || lower.includes("regulation")) {
        quickButtons = [
          { label: "Regulations & Syllabus", url: CMRTC_INFO.regulationsUrl },
        ];
      } else if (
        lower.includes("map") ||
        lower.includes("location") ||
        lower.includes("address")
      ) {
        quickButtons = [{ label: "Open Google Maps", url: CMRTC_INFO.mapsUrl }];
      } else if (lower.includes("contact") || lower.includes("phone")) {
        quickButtons = [
          { label: "Contact Page", url: CMRTC_INFO.contactUrl },
        ];
      }

      const result = await searchQuery(trimmed);
      const botMsg: ChatMessage = {
        id: makeId(),
        text: result.summary,
        sender: "bot",
        queryRef: trimmed,
        timestamp: new Date(),
        sources: result.sources,
        mode: result.mode,
        buttons: quickButtons,
      };
      setMessages((prev) => [...prev, botMsg]);
    } catch {
      const botMsg: ChatMessage = {
        id: makeId(),
        text: `I couldn't reach the CMRTC RAG backend server. Please make sure the Flask backend is running on port 5001.\n\nMeanwhile, you can visit ${CMRTC_INFO.website} or call ${CMRTC_INFO.phones.general[0]}.`,
        sender: "bot",
        queryRef: trimmed,
        timestamp: new Date(),
        buttons: [{ label: "Visit cmrtc.ac.in", url: CMRTC_INFO.website }],
      };
      setMessages((prev) => [...prev, botMsg]);
    } finally {
      setIsTyping(false);
    }
  }, []);

  // Trigger query from landing page CTA cards
  useEffect(() => {
    if (externalQuery?.text) {
      setIsOpen(true);
      handleQueryBackend(externalQuery.text);
    }
  }, [externalQuery, handleQueryBackend]);

  const handleFeedback = useCallback(
    async (messageId: string, rating: "up" | "down") => {
      let target: ChatMessage | undefined;
      setMessages((prev) =>
        prev.map((m) => {
          if (m.id === messageId) {
            target = m;
            return { ...m, feedback: rating };
          }
          return m;
        })
      );
      if (target) {
        await submitFeedback(
          target.queryRef || "",
          target.text,
          rating
        );
      }
    },
    []
  );

  const handleClear = useCallback(() => {
    const fresh = buildWelcomeMessage();
    setMessages([fresh]);
    try {
      window.localStorage.removeItem(STORAGE_KEY);
    } catch {
      // Ignore storage errors
    }
  }, []);

  return (
    <>
      <ChatbotButton isOpen={isOpen} onClick={() => setIsOpen(true)} />
      {isOpen && (
        <ChatWindow
          messages={messages}
          onClose={() => setIsOpen(false)}
          onClear={handleClear}
          onSendMessage={handleDirectResponse}
          onQueryBackend={handleQueryBackend}
          onFeedback={handleFeedback}
          isTyping={isTyping}
          health={health}
        />
      )}
    </>
  );
};

export default ChatbotInterface;
