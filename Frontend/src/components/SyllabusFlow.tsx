import React, { useState } from "react";
import { ArrowLeft, ExternalLink, X } from "lucide-react";
import { CMRTC_INFO } from "../data/cmrtcLinks";

interface SyllabusFlowProps {
  onClose: () => void;
  onSelectQuery: (query: string) => void;
}

const REGULATIONS = [
  { id: "R25", label: "R25 (2025–26+)" },
  { id: "R22", label: "R22 (2022–23+)" },
];

const PROGRAMS = [
  { id: "B.Tech - CSE", label: "B.Tech CSE" },
  { id: "B.Tech - CSM (AI & ML)", label: "CSE (AI & ML)" },
  { id: "B.Tech - CSD (Data Science)", label: "CSE (DS)" },
  { id: "B.Tech - IT", label: "B.Tech IT" },
  { id: "B.Tech - ECE", label: "B.Tech ECE" },
  { id: "M.Tech", label: "M.Tech" },
  { id: "MBA", label: "MBA" },
];

export const SyllabusFlow: React.FC<SyllabusFlowProps> = ({
  onClose,
  onSelectQuery,
}) => {
  const [step, setStep] = useState<"regulation" | "department" | "link">(
    "regulation"
  );
  const [regulation, setRegulation] = useState("");
  const [department, setDepartment] = useState("");

  const handleBack = () => {
    if (step === "link") setStep("department");
    else if (step === "department") setStep("regulation");
    else onClose();
  };

  return (
    <div className="mx-3 mb-3 p-3 bg-indigo-50/70 border border-indigo-200 rounded-xl text-xs">
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-1.5">
          {step !== "regulation" && (
            <button
              type="button"
              onClick={handleBack}
              className="p-1 rounded hover:bg-indigo-100 text-cmrtc-navy"
              aria-label="Go back"
            >
              <ArrowLeft size={14} />
            </button>
          )}
          <span className="font-semibold text-cmrtc-navy">
            {step === "regulation" && "Step 1: Select Regulation"}
            {step === "department" &&
              `Step 2: Select Program (${regulation})`}
            {step === "link" && `${regulation} • ${department}`}
          </span>
        </div>
        <button
          type="button"
          onClick={onClose}
          className="p-1 rounded hover:bg-indigo-100 text-slate-500"
          aria-label="Close syllabus selector"
        >
          <X size={14} />
        </button>
      </div>

      {step === "regulation" && (
        <div className="flex flex-wrap gap-2">
          {REGULATIONS.map((reg) => (
            <button
              key={reg.id}
              type="button"
              onClick={() => {
                setRegulation(reg.id);
                setStep("department");
              }}
              className="px-3 py-1.5 bg-white border border-cmrtc-navy/30 hover:bg-cmrtc-navy hover:text-white text-cmrtc-navy font-medium rounded-lg transition-colors"
            >
              {reg.label}
            </button>
          ))}
        </div>
      )}

      {step === "department" && (
        <div className="flex flex-wrap gap-1.5">
          {PROGRAMS.map((prog) => (
            <button
              key={prog.id}
              type="button"
              onClick={() => {
                setDepartment(prog.id);
                setStep("link");
              }}
              className="px-2.5 py-1.5 bg-white border border-cmrtc-navy/30 hover:bg-cmrtc-navy hover:text-white text-cmrtc-navy font-medium rounded-lg transition-colors"
            >
              {prog.label}
            </button>
          ))}
        </div>
      )}

      {step === "link" && (
        <div className="space-y-2">
          <p className="text-slate-700">
            Access official <strong>{regulation}</strong> curriculum and
            course structures for <strong>{department}</strong>:
          </p>
          <div className="flex flex-wrap gap-2">
            <a
              href={CMRTC_INFO.regulationsUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-cmrtc-navy text-white hover:bg-cmrtc-navy-light font-medium"
            >
              Regulations & Syllabus <ExternalLink size={12} />
            </a>
            <a
              href={CMRTC_INFO.syllabusUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-white border border-cmrtc-navy/30 text-cmrtc-navy hover:bg-slate-50 font-medium"
            >
              Syllabus Portal <ExternalLink size={12} />
            </a>
            <button
              type="button"
              onClick={() => {
                onSelectQuery(
                  `Tell me about ${regulation} academic regulations and syllabus for ${department} at CMRTC`
                );
                onClose();
              }}
              className="px-3 py-1.5 rounded-lg bg-cmrtc-gold-light text-cmrtc-navy hover:bg-amber-200 font-medium"
            >
              Ask Mitra
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
