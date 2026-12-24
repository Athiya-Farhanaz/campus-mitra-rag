import React from "react";
import { Calendar, ExternalLink } from "lucide-react";
import { CMRTC_EVENTS } from "../data/cmrtcLinks";

interface EventsDropdownProps {
  onSelect: (query: string) => void;
  onClose: () => void;
}

const EventsDropdown: React.FC<EventsDropdownProps> = ({
  onSelect,
  onClose,
}) => {
  return (
    <div className="bg-slate-50 px-3 py-2.5 text-sm border-t border-slate-200 max-h-56 overflow-y-auto custom-scrollbar">
      <h4 className="font-semibold text-cmrtc-navy text-xs uppercase tracking-wider mb-2">
        Campus Events & Hackathons
      </h4>
      <div className="space-y-2">
        {CMRTC_EVENTS.map((event) => (
          <button
            key={event.id}
            type="button"
            className="w-full text-left bg-white p-2.5 rounded-lg border border-slate-200 hover:border-cmrtc-navy/40 hover:bg-blue-50/40 transition-colors"
            onClick={() => {
              onSelect(event.query);
              onClose();
            }}
          >
            <div className="flex items-start gap-2">
              <Calendar
                size={16}
                className="text-cmrtc-maroon mt-0.5 flex-shrink-0"
              />
              <div className="min-w-0 flex-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-slate-800 text-xs">
                    {event.name}
                  </span>
                  <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-cmrtc-gold-light text-cmrtc-navy font-medium whitespace-nowrap">
                    {event.tag}
                  </span>
                </div>
                <p className="text-[11px] text-slate-600 mt-0.5 leading-snug">
                  {event.description}
                </p>
                {event.link && (
                  <a
                    href={event.link}
                    target="_blank"
                    rel="noopener noreferrer"
                    onClick={(e) => e.stopPropagation()}
                    className="inline-flex items-center gap-1 text-[11px] text-cmrtc-navy hover:underline mt-1"
                  >
                    Learn more <ExternalLink size={10} />
                  </a>
                )}
              </div>
            </div>
          </button>
        ))}
      </div>
    </div>
  );
};

export default EventsDropdown;
