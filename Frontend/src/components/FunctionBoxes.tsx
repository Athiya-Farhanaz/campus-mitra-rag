import React, { useState } from "react";
import {
  MapPin,
  Briefcase,
  Phone,
  Award,
  FileText,
  UserCheck,
} from "lucide-react";
import { CMRTC_INFO } from "../data/cmrtcLinks";
import { SyllabusFlow } from "./SyllabusFlow";

interface FunctionBoxesProps {
  onSelect: (
    query: string,
    directResponse?: string,
    actionButtons?: { label: string; url: string }[]
  ) => void;
  onQueryBackend: (query: string) => void;
}

const FunctionBoxes: React.FC<FunctionBoxesProps> = ({
  onSelect,
  onQueryBackend,
}) => {
  const [showSyllabus, setShowSyllabus] = useState(false);

  const items = [
    {
      id: "campusMap",
      name: "Campus Map",
      icon: <MapPin size={18} className="text-blue-700" />,
      bgColor: "bg-blue-50 border-blue-200 hover:bg-blue-100",
      onClick: () =>
        onSelect(
          "Where is CMRTC located?",
          `**CMR Technical Campus Location**\n${CMRTC_INFO.address}\n\nLandmark: Opposite Niraj International School (~20 km from Secunderabad, TSRTC Bus No. 229).`,
          [{ label: "Open Google Maps", url: CMRTC_INFO.mapsUrl }]
        ),
    },
    {
      id: "placements",
      name: "Placements",
      icon: <Briefcase size={18} className="text-emerald-700" />,
      bgColor: "bg-emerald-50 border-emerald-200 hover:bg-emerald-100",
      onClick: () =>
        onSelect(
          "CMRTC Placements overview",
          "**CMRTC Placements (2024–25 Highlights)**\n• Highest Package: Up to ₹44 – ₹45 LPA (on/off-campus)\n• Average Package: ~₹4 – ₹6 LPA (higher for CSE, AI/ML, DS, IT)\n• Median Package (NIRF): ~₹4.2 – ₹4.5 LPA\n• Top Recruiters: Amazon, Walmart, S&P Global, Hexagon, Accenture, Capgemini, Cognizant, Infosys, TCS, Wipro, Tech Mahindra.",
          [{ label: "CMRTC Website", url: CMRTC_INFO.website }]
        ),
    },
    {
      id: "contacts",
      name: "Contacts",
      icon: <Phone size={18} className="text-purple-700" />,
      bgColor: "bg-purple-50 border-purple-200 hover:bg-purple-100",
      onClick: () =>
        onSelect(
          "CMRTC Important Contact Numbers",
          `**Official CMRTC Contacts**\n• UG / General Admissions: ${CMRTC_INFO.phones.general.join(", ")}\n• MBA Admissions: ${CMRTC_INFO.phones.mba}\n• Admissions Email: ${CMRTC_INFO.emails.admissions}\n• General Email: ${CMRTC_INFO.emails.info}\n• CSE HOD: ${CMRTC_INFO.emails.cse}`,
          [{ label: "Contact Page", url: CMRTC_INFO.contactUrl }]
        ),
    },
    {
      id: "cutoffs",
      name: "EAPCET Cutoff",
      icon: <Award size={18} className="text-rose-700" />,
      bgColor: "bg-rose-50 border-rose-200 hover:bg-rose-100",
      onClick: () =>
        onSelect(
          "CMRTC EAPCET Cutoffs (Code: CMRG)",
          "**TS/TG EAPCET Closing Ranks — OC General (Code: CMRG)**\n• CSE: ~24,156 (2025) | ~27,585 (2024)\n• CSM (AI & ML): ~24,122 (2025) | ~31,509 (2024)\n• CSD (Data Science): ~27,677 (2025) | ~34,680 (2024)\n• ECE: ~28,322 (2025) | ~37,173 (2024)\n\nNote: Reserved categories (BC/SC/ST/EWS) and female quota ranks extend higher. Cutoffs vary each counselling year.",
          [{ label: "Admissions Info", url: CMRTC_INFO.website }]
        ),
    },
    {
      id: "syllabus",
      name: "Syllabus",
      icon: <FileText size={18} className="text-indigo-700" />,
      bgColor: "bg-indigo-50 border-indigo-200 hover:bg-indigo-100",
      onClick: () => setShowSyllabus((prev) => !prev),
    },
    {
      id: "attendance",
      name: "BeeS ERP",
      icon: <UserCheck size={18} className="text-amber-700" />,
      bgColor: "bg-amber-50 border-amber-200 hover:bg-amber-100",
      onClick: () =>
        onSelect(
          "Check Attendance / Student ERP Portal",
          "CMRTC uses the **BeeS ERP** portal for student attendance, internal marks, timetables, and profiles. Minimum **75%** aggregate attendance is required per semester.",
          [
            { label: "Open BeeS ERP", url: CMRTC_INFO.erpPortal },
            { label: "CMRTC Official Site", url: CMRTC_INFO.website },
          ]
        ),
    },
  ];

  return (
    <div className="bg-slate-50 border-b border-slate-200">
      <div className="grid grid-cols-3 gap-2 p-2.5">
        {items.map((item) => (
          <button
            key={item.id}
            type="button"
            onClick={item.onClick}
            className={`flex flex-col items-center justify-center py-2 px-1.5 rounded-xl border transition-colors ${item.bgColor}`}
          >
            <div className="mb-1">{item.icon}</div>
            <span className="text-[11px] font-medium text-slate-800 text-center leading-tight">
              {item.name}
            </span>
          </button>
        ))}
      </div>
      {showSyllabus && (
        <SyllabusFlow
          onClose={() => setShowSyllabus(false)}
          onSelectQuery={onQueryBackend}
        />
      )}
    </div>
  );
};

export default FunctionBoxes;
