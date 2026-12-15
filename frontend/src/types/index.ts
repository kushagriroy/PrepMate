export interface User {
  id: string;
  name: string;
  email: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface Question {
  id: string;
  interview_id: string;
  question_text: string;
  expected_concepts: string[];
  topic: string;
  category: string;
  difficulty: string;
  sequence_number: number;
  is_followup: boolean;
}

export interface Interview {
  id: string;
  user_id: string;
  interview_type: string;
  difficulty: string;
  domain: string;
  num_questions: number;
  status: string;
  is_demo: boolean;
  started_at?: string | null;
  completed_at?: string | null;
  created_at: string;
  questions: Question[];
  overall_score?: number | null;
}

export interface InterviewListItem {
  id: string;
  interview_type: string;
  difficulty: string;
  domain: string;
  num_questions: number;
  status: string;
  is_demo: boolean;
  started_at?: string | null;
  completed_at?: string | null;
  created_at: string;
  overall_score?: number | null;
}

export interface PaginatedInterviews {
  items: InterviewListItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ProcessingJob {
  id: string;
  interview_id: string;
  event_id: string;
  job_type: string;
  status: string;
  retry_count: number;
  error_message?: string | null;
  created_at: string;
  updated_at: string;
}

export interface InterviewStatus {
  interview_id: string;
  interview_status: string;
  stage: string;
  progress_percent: number;
  answered_questions: number;
  total_questions: number;
  jobs: ProcessingJob[];
  report_ready: boolean;
}

export interface QuestionEvaluation {
  question_id?: string;
  sequence_number: number;
  topic: string;
  difficulty?: string;
  question_text: string;
  answer_text: string;
  overall_score: number;
  technical_score: number;
  communication_score: number;
  relevance_score: number;
  structure_score: number;
  behavioral_score?: number;
  strengths: string[];
  weaknesses: string[];
  missing_concepts?: string[];
  feedback: string;
  suggested_answer: string;
}

export interface InterviewReport {
  id: string;
  interview_id: string;
  overall_score: number;
  pdf_url?: string | null;
  generated_at: string;
  report_data: {
    is_demo?: boolean;
    candidate: { id?: string; name: string; email: string };
    interview_date: string;
    duration_minutes: number;
    interview_category: string;
    domain: string;
    difficulty: string;
    overall_score: number;
    scores: {
      technical: number;
      communication: number;
      relevance: number;
      structure: number;
      behavioral: number;
    };
    filler_word_stats: {
      total_fillers: number;
      total_words: number;
      filler_rate_percent: number;
      breakdown?: Record<string, number>;
    };
    question_evaluations: QuestionEvaluation[];
    strong_answers: Array<{ sequence_number: number; topic: string; score: number }>;
    weak_answers: Array<{ sequence_number: number; topic: string; score: number }>;
    recommended_topics: string[];
    improvement_plan: string[];
  };
}

export interface DashboardAnalytics {
  total_interviews_completed: number;
  average_score: number;
  highest_score: number;
  technical_average: number;
  communication_average: number;
  recent_interviews: Array<{
    id: string;
    interview_type: string;
    difficulty: string;
    domain: string;
    status: string;
    is_demo: boolean;
    created_at: string;
    overall_score: number | null;
  }>;
  weakest_topics: Array<{ topic: string; average_score: number; attempts: number }>;
  performance_over_time: Array<{
    interview_id: string;
    date: string;
    domain: string;
    category: string;
    overall_score: number;
    technical_score: number;
    communication_score: number;
  }>;
  filler_word_statistics: {
    total_fillers: number;
    total_words: number;
    filler_rate_percent: number;
    top_fillers: Array<{ word: string; count: number }>;
  };
}

export interface PerformanceAnalytics {
  category_breakdown: Array<{ category: string; average_score: number; count: number }>;
  difficulty_breakdown: Array<{ difficulty: string; average_score: number; count: number }>;
  domain_breakdown: Array<{ domain: string; average_score: number; count: number }>;
  score_trend: Array<{
    interview_id: string;
    date: string;
    domain: string;
    overall_score: number;
    technical: number;
    communication: number;
    relevance: number;
    structure: number;
  }>;
}
