export const CMRTC_INFO = {
  name: "CMR Technical Campus",
  shortName: "CMRTC",
  assistantName: "Mitra",
  eapcetCode: "CMRG",
  website: "https://cmrtc.ac.in/",
  erpPortal: "https://cmrtcerp.com/",
  regulationsUrl: "https://cmrtc.ac.in/academics-regulations/",
  syllabusUrl: "https://cmrtc.ac.in/syllabus/",
  contactUrl: "https://cmrtc.ac.in/contact-us/",
  mapsUrl: "https://www.google.com/maps/search/?api=1&query=17.59737,78.48692",
  address:
    "Kandlakoya (V), Medchal Road, Near Nehru ORR Exit No. 6, Hyderabad – 501401, Telangana",
  phones: {
    general: ["+91-9100760559", "+91-9100470559", "+91-9247033441"],
    mba: "+91-9246848418",
  },
  emails: {
    admissions: "admissions@cmrtc.ac.in",
    info: "info@cmrtc.ac.in",
    cse: "hod.cse@cmrtc.ac.in",
  },
};

export interface CampusEvent {
  id: string;
  name: string;
  tag: string;
  description: string;
  query: string;
  link?: string;
}

export const CMRTC_EVENTS: CampusEvent[] = [
  {
    id: "yugmora",
    name: "YUGMORA '26",
    tag: "24-Hr National Hackathon",
    description:
      "National-level hackathon focused on UN SDG tracks, system architecture, and live prototypes.",
    query: "Tell me about YUGMORA 26 hackathon at CMRTC",
  },
  {
    id: "agrithon",
    name: "AgriThon 2026",
    tag: "AI Hackathon",
    description:
      "6-hour internal hackathon by CSE (AI & ML), AI Club, and IIC solving agriculture challenges.",
    query: "Tell me about AgriThon 2026 at CMRTC",
  },
  {
    id: "technovanza",
    name: "Technovanza (Internal SIH)",
    tag: "Innovation",
    description:
      "Internal Smart India Hackathon selection round judged by industry experts and scientists.",
    query: "Tell me about Technovanza internal SIH at CMRTC",
  },
  {
    id: "vasudhaivathkam",
    name: "Vasudhaivathkam Fest",
    tag: "Cultural & Social",
    description:
      "Cultural & awareness fest with NSS, Akriti Club, and student competitions.",
    query: "Tell me about Vasudhaivathkam Fest at CMRTC",
  },
];

export interface CampusClub {
  name: string;
  category: "Technical" | "Chapter" | "Cultural & Social";
  description: string;
  query: string;
}

export const CMRTC_CLUBS: CampusClub[] = [
  {
    name: "CodeOHolics Club",
    category: "Technical",
    description: "Competitive programming, DSA practice, and coding contests.",
    query: "Tell me about CodeOHolics Club and coding clubs at CMRTC",
  },
  {
    name: "ACSE (CSE Association)",
    category: "Technical",
    description: "Seminars, coding games, quizzes, and technical presentations.",
    query: "Tell me about ACSE club at CMRTC",
  },
  {
    name: "Intel Club & AI Club",
    category: "Technical",
    description: "AI/ML workshops, Agrithon, and emerging tech projects.",
    query: "Tell me about Intel Club and AI Club at CMRTC",
  },
  {
    name: "Idea Genesis Club",
    category: "Technical",
    description: "Startup ideation, prototyping, and AICTE IDEA Lab projects.",
    query: "Tell me about Idea Genesis Club and IDEA Lab at CMRTC",
  },
  {
    name: "IEEE Student Branch",
    category: "Chapter",
    description: "Global engineering professional chapter and conferences.",
    query: "Tell me about IEEE and professional chapters at CMRTC",
  },
  {
    name: "CSI & ISTE Chapters",
    category: "Chapter",
    description: "Computer Society of India and ISTE technical activities.",
    query: "Tell me about CSI and ISTE student chapters at CMRTC",
  },
  {
    name: "AIMERS Society",
    category: "Chapter",
    description: "AI Medical and Engineering Researchers student society.",
    query: "Tell me about AIMERS student chapter at CMRTC",
  },
  {
    name: "Film & Photography Club",
    category: "Cultural & Social",
    description: "Campus media, event coverage, and creative filmmaking.",
    query: "Tell me about Film and Photography Club at CMRTC",
  },
  {
    name: "Akriti Club",
    category: "Cultural & Social",
    description: "Fine arts, rangoli, creative design, and cultural fests.",
    query: "Tell me about Akriti Club at CMRTC",
  },
  {
    name: "Sahaya Club & NSS",
    category: "Cultural & Social",
    description: "Community outreach drives, blood donation, and social service.",
    query: "Tell me about Sahaya Club and NSS at CMRTC",
  },
];

export const SUGGESTED_PROMPTS = [
  "What is the EAPCET code for CMRTC?",
  "Tell me about B.Tech fees and hostel fees",
  "How are placements and top recruiters?",
  "What are the bus transport routes and fees?",
];
