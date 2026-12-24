import React from "react";
import { MessageCircle } from "lucide-react";

interface ChatbotButtonProps {
  onClick: () => void;
  isOpen: boolean;
}

const ChatbotButton: React.FC<ChatbotButtonProps> = ({ onClick, isOpen }) => {
  if (isOpen) return null;

  return (
    <button
      onClick={onClick}
      className="fixed bottom-5 right-5 z-50 bg-gradient-to-r from-cmrtc-navy to-cmrtc-maroon hover:from-cmrtc-navy-light hover:to-cmrtc-maroon-dark text-white rounded-full px-5 py-3.5 shadow-xl flex items-center gap-2.5 transition-all duration-300 transform hover:scale-105 focus:outline-none focus:ring-4 focus:ring-cmrtc-gold/50"
      aria-label="Open CMRTC chatbot"
    >
      <div className="relative">
        <MessageCircle size={24} />
        <span className="absolute -top-1 -right-1 bg-cmrtc-gold border-2 border-cmrtc-navy rounded-full w-3 h-3 animate-pulse" />
      </div>
      <div className="flex flex-col items-start leading-tight">
        <span className="font-semibold text-sm">Ask Mitra</span>
        <span className="text-[10px] text-white/80">CMRTC Assistant</span>
      </div>
    </button>
  );
};

export default ChatbotButton;
