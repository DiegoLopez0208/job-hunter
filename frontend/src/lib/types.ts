export interface JobResult {
    title: string;
    company: string;
    location: string;
    salary_range: string | null;
    requirements: string[];
    posting_date: string;
    freshness_score: number;
    url: string;
    source: string;
    description?: string;
}

export interface CVData {
    user_id: string;
    filename: string;
    sections: Record<string, string>;
    keywords: string[];
    full_text?: string;
}

export interface ATSScoreResponse {
    total_score: number;
    breakdown: Record<string, number>;
    keywords_found: string[];
    keywords_missing: string[];
    rejection_flags: string[];
}

export interface SkillGapItem {
  skill: string;
  severity: "critical" | "important" | "nice_to_have";
  impact: string;
}

export interface SkillGapResult {
  match_percentage: number;
  matched_skills: string[];
  missing_skills: SkillGapItem[];
  top_gaps: string[];
  quick_wins: string[];
  market_insight: string;
}

export interface CareerCoachingResult {
  roadmap?: string[];
  certifications?: string[];
  free_courses?: string[];
  paid_courses?: string[];
  quick_wins?: string[];
  niches?: string[];
  alerts?: string[];
  next_step?: string[];
  raw?: string;
}

export interface PipelineStep {
  step: number;
  name: string;
  status: "running" | "completed" | "error";
  data?: {
    ats_score?: number;
    ats_breakdown?: Record<string, number>;
    ats_flags?: string[];
    ats_matched?: string[];
    ats_missing?: string[];
    ats_strengths?: string[];
    ats_weaknesses?: string[];
    interview_questions?: InterviewQA[];
    cover_letter?: string;
    optimized_cv?: string;
    cv_diff?: Record<string, any>;
    skill_gap?: SkillGapResult;
    career_coaching?: CareerCoachingResult;
  };
  error?: string;
}

export interface InterviewQA {
    category: "technical" | "behavioral" | "culture_fit";
    question: string;
    model_answer: string;
}

export type ApplicationStatus = "saved" | "applied" | "interview" | "offer" | "rejected";

export interface ApplicationRecord {
  id: number;
  user_id: string;
  job_title: string;
  company: string;
  location: string;
  status: ApplicationStatus;
  ats_score: number;
  job_url: string;
  cover_letter?: string | null;
  optimized_cv?: string | null;
  interview_questions?: InterviewQA[] | null;
  notes?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ApplicationStats {
  total: number;
  by_status: Record<string, number>;
  avg_ats_score: number;
  interviews: number;
  offers: number;
}

export interface CVDataStructured {
  name: string;
  contact: { email: string; phone: string; location: string; linkedin: string };
  summary: string;
  experience: { title: string; company: string; location?: string; dates: string; bullets: string[] }[];
  education: { degree: string; school: string; year: string; details: string }[];
  skills: string[] | Record<string, string[]>;
  languages: string[];
  certifications: string[];
}
