import React from "react";
import { Users } from "lucide-react";
import { CMRTC_CLUBS } from "../data/cmrtcLinks";

interface ClubsDropdownProps {
  onSelect: (query: string) => void;
  onClose: () => void;
}

const badgeStyles: Record<string, string> = {
  Technical: "bg-blue-100 text-cmrtc-navy",
  Chapter: "bg-amber-100 text-amber-800",
  "Cultural & Social": "bg-rose-100 text-cmrtc-maroon",
};

const ClubsDropdown: React.FC<ClubsDropdownProps> = ({ onSelect, onClose }) => {
  return (
    <div className="bg-slate-50 px-3 py-2.5 text-sm border-t border-slate-200 max-h-56 overflow-y-auto custom-scrollbar">
      <h4 className="font-semibold text-cmrtc-navy text-xs uppercase tracking-wider mb-2">
        Student Clubs & Chapters (SAC)
      </h4>
      <div className="space-y-1.5">
        {CMRTC_CLUBS.map((club) => (
          <button
            key={club.name}
            type="button"
            onClick={() => {
              onSelect(club.query);
              onClose();
            }}
            className="w-full text-left bg-white p-2 rounded-lg border border-slate-200 hover:border-cmrtc-navy/40 hover:bg-blue-50/40 transition-colors flex items-start gap-2"
          >
            <Users
              size={14}
              className="text-cmrtc-navy mt-0.5 flex-shrink-0"
            />
            <div className="min-w-0 flex-1">
              <div className="flex items-center justify-between gap-1.5">
                <span className="font-medium text-xs text-slate-800 truncate">
                  {club.name}
                </span>
                <span
                  className={`text-[10px] px-1.5 py-0.5 rounded-full font-medium whitespace-nowrap ${
                    badgeStyles[club.category] || "bg-slate-100 text-slate-700"
                  }`}
                >
                  {club.category}
                </span>
              </div>
              <p className="text-[11px] text-slate-500 mt-0.5 leading-snug">
                {club.description}
              </p>
            </div>
          </button>
        ))}
      </div>
    </div>
  );
};

export default ClubsDropdown;
