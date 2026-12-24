import { useState } from "react";
import Head from "next/head";
import {
  ArrowRight,
  Award,
  BookOpen,
  Briefcase,
  Building2,
  Cpu,
  Database,
  ExternalLink,
  FileSearch,
  MapPin,
  MessageSquare,
  Phone,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import ChatbotInterface from "../components/ChatbotInterface";
import { CMRTC_INFO } from "../data/cmrtcLinks";

const STATS = [
  { value: "201–300", label: "NIRF 2025 Band", sub: "Engineering Category" },
  { value: "5,500+", label: "Students", sub: "33,539 Sqm. Campus" },
  { value: "260+", label: "Faculty Members", sub: "Ph.D & Senior Mentors" },
  { value: "5,200+", label: "Placements", sub: "170+ Recruiting Companies" },
  { value: "₹44 LPA", label: "Highest Package", sub: "Top Tech Recruiters" },
  { value: "₹5.5 Cr", label: "Research Grants", sub: "Innovation & IDEA Lab" },
];

const LIVE_QUESTIONS = [
  {
    title: "Admissions & EAPCET Code",
    question: "What is the EAPCET code and admission process for CMRTC?",
    icon: <ShieldCheck size={18} className="text-cmrtc-navy" />,
  },
  {
    title: "Placements & Packages",
    question: "Tell me about placements, packages, and top recruiters at CMRTC",
    icon: <Briefcase size={18} className="text-cmrtc-maroon" />,
  },
  {
    title: "Tuition, Hostel & Bus Fees",
    question: "What are the B.Tech, hostel, and transport fees at CMRTC?",
    icon: <Building2 size={18} className="text-emerald-700" />,
  },
  {
    title: "Clubs, Hackathons & Events",
    question: "What clubs and hackathons are organized at CMRTC?",
    icon: <Sparkles size={18} className="text-amber-600" />,
  },
  {
    title: "R22 & R25 Syllabus",
    question: "Tell me about R22 and R25 academic regulations and syllabus",
    icon: <BookOpen size={18} className="text-indigo-700" />,
  },
  {
    title: "NIRF Ranking & Accreditations",
    question: "What is CMRTC NIRF ranking 2025 and accreditation?",
    icon: <Award size={18} className="text-rose-700" />,
  },
];

const PIPELINE_STEPS = [
  {
    icon: <Database size={20} className="text-cmrtc-navy" />,
    title: "1. Multi-Source Ingestion",
    desc: "Live cmrtc.ac.in web scraper + PDF circular ingestor + curated campus FAQs.",
  },
  {
    icon: <FileSearch size={20} className="text-cmrtc-maroon" />,
    title: "2. Hybrid Vector Search",
    desc: "FAISS + all-MiniLM-L6-v2 embeddings with automatic TF-IDF & keyword fallback.",
  },
  {
    icon: <Cpu size={20} className="text-indigo-700" />,
    title: "3. Grounded Gemini LLM",
    desc: "Context-grounded answers with clickable source citations & zero hallucinated links.",
  },
  {
    icon: <MessageSquare size={20} className="text-emerald-700" />,
    title: "4. Mitra Assistant UI",
    desc: "Voice input, R22/R25 syllabus flow, feedback ratings, history persistence & Ctrl+K.",
  },
];

export default function Home() {
  const [externalQuery, setExternalQuery] = useState<{
    text: string;
    nonce: number;
  } | null>(null);

  const askMitra = (question: string) => {
    setExternalQuery({ text: question, nonce: Date.now() });
  };

  return (
    <>
      <Head>
        <title>CMR Technical Campus (CMRTC) — Mitra AI RAG Chatbot</title>
      </Head>

      <div className="min-h-screen flex flex-col bg-slate-50">
        {/* Top Bar */}
        <header className="bg-cmrtc-navy text-white border-b-4 border-cmrtc-gold sticky top-0 z-30 shadow-md">
          <div className="max-w-6xl mx-auto px-5 py-3.5 flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="w-11 h-11 rounded-xl bg-cmrtc-maroon border border-cmrtc-gold flex items-center justify-center font-extrabold text-cmrtc-gold-light text-sm shadow-inner">
                CMRG
              </div>
              <div>
                <h1 className="text-base sm:text-lg font-bold tracking-tight leading-tight">
                  {CMRTC_INFO.name}
                </h1>
                <p className="text-[11px] text-white/80">
                  UGC Autonomous • NAAC &apos;A&apos; Grade • NBA Accredited •
                  NIRF 201–300 (2025) • JNTUH
                </p>
              </div>
            </div>

            <div className="flex items-center gap-2.5 text-xs">
              <span className="hidden md:inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-white/10 text-white/80 border border-white/15">
                Press <kbd className="font-mono font-semibold text-white">Ctrl+K</kbd> to chat
              </span>
              <a
                href={CMRTC_INFO.erpPortal}
                target="_blank"
                rel="noopener noreferrer"
                className="px-3 py-1.5 rounded-full bg-white/10 hover:bg-white/20 transition-colors"
              >
                BeeS ERP
              </a>
              <a
                href={CMRTC_INFO.website}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 px-3 py-1.5 rounded-full bg-cmrtc-maroon hover:bg-cmrtc-maroon-dark font-medium transition-colors"
              >
                cmrtc.ac.in <ExternalLink size={12} />
              </a>
            </div>
          </div>
        </header>

        {/* Main Content */}
        <main className="flex-1 max-w-6xl w-full mx-auto px-5 py-10 space-y-10">
          {/* Hero Banner */}
          <section className="relative overflow-hidden bg-gradient-to-br from-cmrtc-navy via-cmrtc-navy-light to-cmrtc-maroon rounded-3xl p-8 sm:p-12 text-white shadow-xl">
            <div className="absolute -top-16 -right-16 w-64 h-64 bg-cmrtc-gold/15 rounded-full blur-3xl pointer-events-none" />
            <div className="relative z-10 max-w-3xl">
              <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/15 text-cmrtc-gold-light text-xs font-medium mb-4 border border-white/15">
                <Sparkles size={13} />
                RAG-Powered Official Campus Assistant
              </div>
              <h2 className="text-3xl sm:text-4xl lg:text-[2.65rem] font-extrabold leading-tight">
                Meet {CMRTC_INFO.assistantName} — Intelligent AI Guide for CMR
                Technical Campus
              </h2>
              <p className="mt-4 text-white/85 text-sm sm:text-base leading-relaxed">
                &ldquo;Think Placements, Think CMR.&rdquo; Get instant,
                source-cited answers grounded in official{" "}
                <strong>cmrtc.ac.in</strong> pages covering B.Tech, M.Tech &amp;
                MBA admissions, EAPCET code <strong>CMRG</strong>, R22/R25
                syllabus, placements, fees, hostels, transport, clubs, and
                hackathons.
              </p>

              <div className="mt-7 flex flex-wrap items-center gap-3 text-xs sm:text-sm font-semibold">
                <button
                  type="button"
                  onClick={() =>
                    askMitra("Give me a quick overview of CMR Technical Campus")
                  }
                  className="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-white text-cmrtc-navy hover:bg-cmrtc-gold-light transition-colors shadow-lg"
                >
                  Start Chatting with Mitra <ArrowRight size={16} />
                </button>
                <span className="px-4 py-2.5 rounded-full bg-white/10 text-white border border-white/25 text-xs">
                  EAPCET Code: {CMRTC_INFO.eapcetCode} • Est. 2009
                </span>
              </div>
            </div>
          </section>

          {/* Verified CMRTC Metrics */}
          <section className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3.5">
            {STATS.map((stat) => (
              <div
                key={stat.label}
                className="bg-white rounded-2xl border border-slate-200 p-4 text-center shadow-sm hover:shadow-md transition-shadow"
              >
                <div className="text-xl sm:text-2xl font-extrabold text-cmrtc-navy">
                  {stat.value}
                </div>
                <div className="text-xs font-semibold text-slate-800 mt-1">
                  {stat.label}
                </div>
                <div className="text-[10px] text-slate-500 mt-0.5">
                  {stat.sub}
                </div>
              </div>
            ))}
          </section>

          {/* Interactive Try-It Prompts */}
          <section>
            <div className="flex flex-wrap items-end justify-between gap-2 mb-4">
              <div>
                <h3 className="text-lg font-bold text-slate-900">
                  Try Asking Mitra Right Now
                </h3>
                <p className="text-xs text-slate-500">
                  Click any card to open the assistant and run a live RAG query
                </p>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {LIVE_QUESTIONS.map((item) => (
                <button
                  key={item.title}
                  type="button"
                  onClick={() => askMitra(item.question)}
                  className="text-left group bg-white p-4 rounded-2xl border border-slate-200 shadow-sm hover:border-cmrtc-navy/40 hover:shadow-md transition-all flex items-start gap-3"
                >
                  <div className="p-2 rounded-xl bg-slate-100 group-hover:bg-cmrtc-gold-light/60 transition-colors flex-shrink-0">
                    {item.icon}
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="font-semibold text-sm text-slate-900 flex items-center justify-between gap-2">
                      <span>{item.title}</span>
                      <ArrowRight
                        size={14}
                        className="text-slate-300 group-hover:text-cmrtc-maroon group-hover:translate-x-0.5 transition-all flex-shrink-0"
                      />
                    </div>
                    <p className="text-xs text-slate-500 mt-1 leading-snug">
                      &ldquo;{item.question}&rdquo;
                    </p>
                  </div>
                </button>
              ))}
            </div>
          </section>

          {/* RAG Architecture Strip */}
          <section className="bg-white rounded-3xl border border-slate-200 p-6 sm:p-8 shadow-sm">
            <h3 className="text-lg font-bold text-slate-900 mb-1">
              How the RAG Architecture Works
            </h3>
            <p className="text-xs text-slate-500 mb-5">
              End-to-end Retrieval-Augmented Generation pipeline built with
              Flask, FAISS / TF-IDF, Google Gemini, and Next.js
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              {PIPELINE_STEPS.map((step) => (
                <div
                  key={step.title}
                  className="p-4 rounded-2xl bg-slate-50 border border-slate-200/80"
                >
                  <div className="mb-2.5">{step.icon}</div>
                  <h4 className="font-bold text-xs text-slate-900 mb-1">
                    {step.title}
                  </h4>
                  <p className="text-[11px] text-slate-600 leading-relaxed">
                    {step.desc}
                  </p>
                </div>
              ))}
            </div>
          </section>

          {/* Contact Strip */}
          <section className="bg-cmrtc-navy text-white rounded-2xl p-5 flex flex-wrap items-center justify-between gap-4 text-xs">
            <div className="flex items-start gap-2">
              <MapPin
                size={16}
                className="text-cmrtc-gold mt-0.5 flex-shrink-0"
              />
              <span className="text-white/90">{CMRTC_INFO.address}</span>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <span className="inline-flex items-center gap-1.5 text-white/90">
                <Phone size={14} className="text-cmrtc-gold" />
                {CMRTC_INFO.phones.general[0]}
              </span>
              <a
                href={`mailto:${CMRTC_INFO.emails.admissions}`}
                className="px-3 py-1 rounded-full bg-cmrtc-maroon hover:bg-cmrtc-maroon-dark font-medium transition-colors"
              >
                {CMRTC_INFO.emails.admissions}
              </a>
            </div>
          </section>
        </main>

        <footer className="text-center text-xs text-slate-500 py-5 border-t border-slate-200 bg-white">
          CMRTC RAG Chatbot Project (Mitra) • Official data sourced from{" "}
          <a
            href={CMRTC_INFO.website}
            target="_blank"
            rel="noopener noreferrer"
            className="text-cmrtc-navy font-medium hover:underline"
          >
            cmrtc.ac.in
          </a>
        </footer>

        <ChatbotInterface externalQuery={externalQuery} />
      </div>
    </>
  );
}
