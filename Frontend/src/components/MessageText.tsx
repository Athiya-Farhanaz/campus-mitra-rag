import React from "react";

interface MessageTextProps {
  text: string;
  isUser?: boolean;
}

const TOKEN_REGEX = /(\*\*[^*]+\*\*|https?:\/\/[^\s),]+)/g;

const renderInline = (line: string, isUser: boolean) => {
  const parts = line.split(TOKEN_REGEX);
  return parts.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return (
        <strong key={idx} className="font-semibold">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (/^https?:\/\//.test(part)) {
      const cleanedUrl = part.replace(/[.;:]+$/, "");
      const trailing = part.slice(cleanedUrl.length);
      return (
        <React.Fragment key={idx}>
          <a
            href={cleanedUrl}
            target="_blank"
            rel="noopener noreferrer"
            className={`underline break-all ${
              isUser
                ? "text-cmrtc-gold-light hover:text-white"
                : "text-cmrtc-navy hover:text-cmrtc-maroon"
            }`}
          >
            {cleanedUrl}
          </a>
          {trailing}
        </React.Fragment>
      );
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>;
  });
};

export const MessageText: React.FC<MessageTextProps> = ({
  text,
  isUser = false,
}) => {
  const lines = text.split("\n");
  return (
    <div className="space-y-1 text-sm leading-relaxed break-words">
      {lines.map((line, i) => {
        if (!line.trim()) {
          return <div key={i} className="h-1" />;
        }
        return <p key={i}>{renderInline(line, isUser)}</p>;
      })}
    </div>
  );
};
