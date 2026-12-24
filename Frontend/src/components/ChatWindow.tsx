import React, { useState, useEffect, useRef } from "react";
import {
  Send,
  X,
  Mic,
  MicOff,
  ChevronDown,
  Loader2,
  Maximize2,
  Minimize2,
  Trash2,
  GraduationCap,
  ExternalLink,
  Copy,
  Check,
  ThumbsUp,
  ThumbsDown,
} from "lucide-react";
import EventsDropdown from "./EventsDropdown";
import ClubsDropdown from "./ClubsDropdown";
import FunctionBoxes from "./FunctionBoxes";
import { MessageText } from "./MessageText";
import { CMRTC_INFO, SUGGESTED_PROMPTS } from "../data/cmrtcLinks";
import type { HealthStatus } from "../services/api";

export interface ChatMessage {
  id: string;
  text: string;
  sender: "user" | "bot";
  timestamp: Date;
  queryRef?: string;
  buttons?: { label: string; url: string }[];
  sources?: string[];
  mode?: string;
  feedback?: "up" | "down";
}

interface ChatWindowProps {
  messages: ChatMessage[];
  onClose: () => void;
  onClear: () => void;
  onSendMessage: (
    query: string,
    directResponse?: string,
    actionButtons?: { label: string; url: string }[]
  ) => void;
  onQueryBackend: (query: string) => void;
  onFeedback: (messageId: string, rating: "up" | "down") => void;
  isTyping: boolean;
  health: HealthStatus | null;
}

const ChatWindow: React.FC<ChatWindowProps> = ({
  messages,
  onClose,
  onClear,
  onSendMessage,
  onQueryBackend,
  onFeedback,
  isTyping,
  health,
}) => {
  const [input, setInput] = useState("");
  const [isRecording, setIsRecording] = useState(false);
  const [voiceError, setVoiceError] = useState<string | null>(null);
  const [isEventsOpen, setIsEventsOpen] = useState(false);
  const [isClubsOpen, setIsClubsOpen] = useState(false);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const recognitionRef = useRef<InstanceType<
    NonNullable<typeof window.webkitSpeechRecognition>
  > | null>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isTyping]);

  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  useEffect(() => {
    const SpeechRec =
      typeof window !== "undefined"
        ? window.SpeechRecognition || window.webkitSpeechRecognition
        : undefined;

    if (SpeechRec) {
      const rec = new SpeechRec();
      rec.continuous = false;
      rec.interimResults = false;
      rec.lang = "en-IN";

      rec.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        setInput(transcript);
        setVoiceError(null);
        setIsRecording(false);
      };

      rec.onerror = (event) => {
        setIsRecording(false);
        setVoiceError(
          event.error === "not-allowed"
            ? "Microphone permission denied."
            : "Could not hear clearly. Please try typing."
        );
      };

      rec.onend = () => setIsRecording(false);
      recognitionRef.current = rec;
    }

    return () => {
      recognitionRef.current?.stop();
    };
  }, []);

  useEffect(() => {
    const handleEsc = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        if (isFullscreen) setIsFullscreen(false);
        else onClose();
      }
    };
    window.addEventListener("keydown", handleEsc);
    return () => window.removeEventListener("keydown", handleEsc);
  }, [isFullscreen, onClose]);

  const handleSend = () => {
    const trimmed = input.trim();
    if (!trimmed) return;
    setVoiceError(null);
    onQueryBackend(trimmed);
    setInput("");
  };

  const handleCopy = async (id: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      setTimeout(() => setCopiedId((prev) => (prev === id ? null : prev)), 1800);
    } catch {
      // Clipboard API may be unavailable in restricted contexts
    }
  };

  const toggleRecording = () => {
    if (!recognitionRef.current) {
      setVoiceError("Voice input is not supported in this browser.");
      return;
    }
    setVoiceError(null);
    if (isRecording) {
      recognitionRef.current.stop();
    } else {
      setIsRecording(true);
      recognitionRef.current.start();
    }
  };

  const formatTimestamp = (date: Date) =>
    date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

  return (
    <div
      className={`animate-chat-open bg-white shadow-2xl border border-slate-200 flex flex-col fixed z-50 transition-all duration-200 overflow-hidden ${
        isFullscreen
          ? "inset-0 w-screen h-screen rounded-none"
          : "bottom-4 right-4 w-[calc(100vw-2rem)] sm:w-[26.5rem] h-[min(38rem,calc(100vh-2rem))] rounded-2xl"
      }`}
    >
      {/* Header */}
      <div className="bg-gradient-to-r from-cmrtc-navy to-cmrtc-navy-light text-white px-4 py-3 flex items-center justify-between border-b-2 border-cmrtc-gold">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="w-9 h-9 rounded-full bg-cmrtc-maroon border border-cmrtc-gold/70 flex items-center justify-center flex-shrink-0">
            <GraduationCap size={20} className="text-cmrtc-gold-light" />
          </div>
          <div className="min-w-0">
            <h2 className="text-sm font-bold leading-tight truncate">
              {CMRTC_INFO.assistantName} — {CMRTC_INFO.shortName} Assistant
            </h2>
            <div className="flex items-center gap-1.5 text-[11px] text-white/80">
              <span
                className={`w-2 h-2 rounded-full ${
                  health ? "bg-emerald-400" : "bg-amber-400"
                }`}
              />
              <span className="truncate">
                {health
                  ? `${health.documents} docs • ${
                      health.llm_enabled
                        ? `Gemini RAG (${health.retrieval_mode})`
                        : `RAG (${health.retrieval_mode.toUpperCase()})`
                    }`
                  : "Offline / connecting to backend"}
              </span>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={onClear}
            className="p-1.5 rounded-full hover:bg-white/15 transition-colors"
            title="Clear chat"
            aria-label="Clear chat"
          >
            <Trash2 size={16} />
          </button>
          <button
            type="button"
            onClick={() => setIsFullscreen((prev) => !prev)}
            className="p-1.5 rounded-full hover:bg-white/15 transition-colors"
            title={isFullscreen ? "Exit fullscreen" : "Fullscreen"}
            aria-label={isFullscreen ? "Exit fullscreen" : "Enter fullscreen"}
          >
            {isFullscreen ? <Minimize2 size={17} /> : <Maximize2 size={17} />}
          </button>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-full hover:bg-white/15 transition-colors"
            title="Close chat (Esc)"
            aria-label="Close chat"
          >
            <X size={18} />
          </button>
        </div>
      </div>

      {/* Scrollable body */}
      <div className="flex-1 overflow-y-auto custom-scrollbar bg-white min-h-0">
        {/* Dropdown pills */}
        <div className="border-b border-slate-200 bg-white">
          <div className="flex items-center gap-2 px-3 py-2">
            <button
              type="button"
              onClick={() => {
                setIsEventsOpen((p) => !p);
                setIsClubsOpen(false);
              }}
              className={`flex items-center gap-1 px-3 py-1.5 rounded-full text-xs font-medium border transition-colors ${
                isEventsOpen
                  ? "bg-cmrtc-navy text-white border-cmrtc-navy"
                  : "bg-slate-100 text-slate-700 border-slate-200 hover:bg-slate-200"
              }`}
            >
              <span>Events</span>
              <ChevronDown
                size={14}
                className={`transition-transform ${
                  isEventsOpen ? "rotate-180" : ""
                }`}
              />
            </button>

            <button
              type="button"
              onClick={() => {
                setIsClubsOpen((p) => !p);
                setIsEventsOpen(false);
              }}
              className={`flex items-center gap-1 px-3 py-1.5 rounded-full text-xs font-medium border transition-colors ${
                isClubsOpen
                  ? "bg-cmrtc-navy text-white border-cmrtc-navy"
                  : "bg-slate-100 text-slate-700 border-slate-200 hover:bg-slate-200"
              }`}
            >
              <span>Clubs</span>
              <ChevronDown
                size={14}
                className={`transition-transform ${
                  isClubsOpen ? "rotate-180" : ""
                }`}
              />
            </button>

            <a
              href={CMRTC_INFO.website}
              target="_blank"
              rel="noopener noreferrer"
              className="ml-auto inline-flex items-center gap-1 text-[11px] font-medium text-cmrtc-maroon hover:underline"
            >
              cmrtc.ac.in <ExternalLink size={11} />
            </a>
          </div>

          {isEventsOpen && (
            <EventsDropdown
              onSelect={onQueryBackend}
              onClose={() => setIsEventsOpen(false)}
            />
          )}
          {isClubsOpen && (
            <ClubsDropdown
              onSelect={onQueryBackend}
              onClose={() => setIsClubsOpen(false)}
            />
          )}
        </div>

        {/* Quick Function Boxes */}
        <FunctionBoxes
          onSelect={onSendMessage}
          onQueryBackend={onQueryBackend}
        />

        {/* Messages */}
        <div className="p-3 space-y-3">
          {messages.map((message, index) => {
            const isUser = message.sender === "user";
            const isWelcome = index === 0 && !isUser;
            return (
              <div
                key={message.id}
                className={`flex ${isUser ? "justify-end" : "justify-start"}`}
              >
                <div
                  className={`max-w-[87%] px-3.5 py-2.5 rounded-2xl shadow-sm ${
                    isUser
                      ? "bg-cmrtc-navy text-white rounded-br-sm"
                      : "bg-slate-100 text-slate-800 rounded-bl-sm border border-slate-200/70"
                  }`}
                >
                  <MessageText text={message.text} isUser={isUser} />

                  {message.buttons && message.buttons.length > 0 && (
                    <div className="mt-2.5 flex flex-wrap gap-1.5">
                      {message.buttons.map((btn, idx) => (
                        <a
                          key={idx}
                          href={btn.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1 bg-cmrtc-maroon hover:bg-cmrtc-maroon-dark text-white px-2.5 py-1 rounded-full text-[11px] font-medium transition-colors"
                        >
                          {btn.label}
                          <ExternalLink size={10} />
                        </a>
                      ))}
                    </div>
                  )}

                  {!isUser && message.sources && message.sources.length > 0 && (
                    <div className="mt-2 pt-1.5 border-t border-slate-200/80 flex flex-wrap gap-x-2 gap-y-1">
                      {message.sources.slice(0, 2).map((src, idx) =>
                        /^https?:\/\//.test(src) ? (
                          <a
                            key={idx}
                            href={src}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-[10px] text-cmrtc-navy/80 hover:text-cmrtc-maroon hover:underline inline-flex items-center gap-0.5 truncate max-w-[190px]"
                          >
                            <ExternalLink size={9} />
                            {src
                              .replace(/^https?:\/\/(www\.)?/, "")
                              .replace(/\/$/, "")}
                          </a>
                        ) : (
                          <span
                            key={idx}
                            className="text-[10px] text-slate-500 inline-flex items-center gap-0.5 truncate max-w-[200px]"
                            title={src}
                          >
                            📄 {src.replace(/^pdf:\/\//, "")}
                          </span>
                        )
                      )}
                    </div>
                  )}

                  <div
                    className={`mt-1.5 flex items-center justify-between gap-3 text-[10px] ${
                      isUser ? "text-white/65" : "text-slate-400"
                    }`}
                  >
                    <span>{formatTimestamp(message.timestamp)}</span>

                    {!isUser && !isWelcome && (
                      <div className="flex items-center gap-1">
                        <button
                          type="button"
                          onClick={() => handleCopy(message.id, message.text)}
                          className="p-1 rounded hover:bg-slate-200 text-slate-500 hover:text-cmrtc-navy transition-colors"
                          title="Copy answer"
                          aria-label="Copy answer"
                        >
                          {copiedId === message.id ? (
                            <Check size={12} className="text-emerald-600" />
                          ) : (
                            <Copy size={12} />
                          )}
                        </button>
                        <button
                          type="button"
                          onClick={() => onFeedback(message.id, "up")}
                          className={`p-1 rounded hover:bg-slate-200 transition-colors ${
                            message.feedback === "up"
                              ? "text-emerald-600"
                              : "text-slate-400 hover:text-emerald-600"
                          }`}
                          title="Helpful"
                          aria-label="Mark response helpful"
                        >
                          <ThumbsUp size={12} />
                        </button>
                        <button
                          type="button"
                          onClick={() => onFeedback(message.id, "down")}
                          className={`p-1 rounded hover:bg-slate-200 transition-colors ${
                            message.feedback === "down"
                              ? "text-rose-600"
                              : "text-slate-400 hover:text-rose-600"
                          }`}
                          title="Not helpful"
                          aria-label="Mark response not helpful"
                        >
                          <ThumbsDown size={12} />
                        </button>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            );
          })}

          {messages.length === 1 && !isTyping && (
            <div className="pt-1">
              <p className="text-[11px] text-slate-500 mb-1.5 font-medium">
                Try asking:
              </p>
              <div className="flex flex-wrap gap-1.5">
                {SUGGESTED_PROMPTS.map((prompt) => (
                  <button
                    key={prompt}
                    type="button"
                    onClick={() => onQueryBackend(prompt)}
                    className="text-left text-[11px] px-2.5 py-1.5 rounded-full bg-white border border-cmrtc-navy/25 text-cmrtc-navy hover:bg-cmrtc-navy hover:text-white transition-colors"
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            </div>
          )}

          {isTyping && (
            <div className="flex justify-start">
              <div className="bg-slate-100 border border-slate-200/70 px-3.5 py-2.5 rounded-2xl rounded-bl-sm flex items-center gap-2 text-xs text-slate-600">
                <Loader2 className="animate-spin text-cmrtc-maroon" size={16} />
                <span>Searching CMRTC knowledge base...</span>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Voice error banner */}
      {voiceError && (
        <div className="px-3 py-1.5 bg-rose-50 border-t border-rose-200 text-[11px] text-rose-700 flex items-center justify-between">
          <span>{voiceError}</span>
          <button
            type="button"
            onClick={() => setVoiceError(null)}
            className="text-rose-500 hover:text-rose-800 font-medium"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* Input area */}
      <div className="p-2.5 border-t border-slate-200 bg-white flex items-center gap-2">
        <input
          ref={inputRef}
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              handleSend();
            }
          }}
          placeholder="Ask about admissions, fees, placements..."
          className="flex-1 px-3.5 py-2 text-sm rounded-full border border-slate-300 focus:outline-none focus:border-cmrtc-navy focus:ring-2 focus:ring-cmrtc-navy/15"
        />
        <button
          type="button"
          onClick={toggleRecording}
          className={`p-2 rounded-full transition-colors ${
            isRecording
              ? "bg-cmrtc-maroon text-white animate-pulse"
              : "bg-slate-100 text-slate-600 hover:bg-slate-200"
          }`}
          title={isRecording ? "Stop listening" : "Voice input"}
          aria-label={isRecording ? "Stop recording" : "Start recording"}
        >
          {isRecording ? <MicOff size={18} /> : <Mic size={18} />}
        </button>
        <button
          type="button"
          onClick={handleSend}
          disabled={!input.trim() || isTyping}
          className="bg-cmrtc-navy hover:bg-cmrtc-navy-light disabled:opacity-40 text-white p-2 rounded-full transition-colors"
          title="Send message"
          aria-label="Send message"
        >
          <Send size={18} />
        </button>
      </div>
    </div>
  );
};

export default ChatWindow;
