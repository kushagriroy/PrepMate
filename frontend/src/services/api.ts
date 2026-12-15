import axios from 'axios';
import type {
  AuthResponse,
  DashboardAnalytics,
  Interview,
  InterviewReport,
  InterviewStatus,
  PaginatedInterviews,
  PerformanceAnalytics,
  Question,
  User,
} from '../types';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1';

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401 && !window.location.pathname.startsWith('/login')) {
      localStorage.removeItem('access_token');
    }
    return Promise.reject(err);
  }
);

export const authService = {
  register: async (name: string, email: string, password: string): Promise<AuthResponse> => {
    const { data } = await api.post<AuthResponse>('/auth/register', { name, email, password });
    return data;
  },
  login: async (email: string, password: string): Promise<AuthResponse> => {
    const { data } = await api.post<AuthResponse>('/auth/login', { email, password });
    return data;
  },
  logout: async (): Promise<void> => {
    await api.post('/auth/logout');
  },
  me: async (): Promise<User> => {
    const { data } = await api.get<User>('/auth/me');
    return data;
  },
};

export const interviewService = {
  create: async (payload: {
    interview_type: string;
    difficulty: string;
    domain: string;
    num_questions: number;
  }): Promise<Interview> => {
    const { data } = await api.post<Interview>('/interviews', payload);
    return data;
  },
  list: async (params: {
    page?: number;
    page_size?: number;
    category?: string;
    status?: string;
    date_from?: string;
    date_to?: string;
  }): Promise<PaginatedInterviews> => {
    const { data } = await api.get<PaginatedInterviews>('/interviews', { params });
    return data;
  },
  get: async (id: string): Promise<Interview> => {
    const { data } = await api.get<Interview>(`/interviews/${id}`);
    return data;
  },
  start: async (id: string): Promise<Interview> => {
    const { data } = await api.post<Interview>(`/interviews/${id}/start`);
    return data;
  },
  submit: async (id: string): Promise<{ interview_id: string; status: string; event_id: string }> => {
    const { data } = await api.post(`/interviews/${id}/submit`);
    return data;
  },
  remove: async (id: string): Promise<void> => {
    await api.delete(`/interviews/${id}`);
  },
  getQuestions: async (id: string): Promise<Question[]> => {
    const { data } = await api.get<Question[]>(`/interviews/${id}/questions`);
    return data;
  },
  getAnswers: async (id: string): Promise<Array<{ id: string; question_id: string; answer_text?: string | null; audio_url?: string | null }>> => {
    const { data } = await api.get(`/interviews/${id}/answers`);
    return data;
  },
  submitTextAnswer: async (interviewId: string, questionId: string, answerText: string) => {
    const { data } = await api.post(`/interviews/${interviewId}/answers`, {
      question_id: questionId,
      answer_text: answerText,
    });
    return data;
  },
  uploadAudioAnswer: async (interviewId: string, questionId: string, audioBlob: Blob, filename = 'recording.webm') => {
    const formData = new FormData();
    formData.append('question_id', questionId);
    formData.append('file', audioBlob, filename);
    const { data } = await api.post(`/interviews/${interviewId}/audio`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return data;
  },
  nextAdaptiveQuestion: async (interviewId: string): Promise<Question> => {
    const { data } = await api.post<Question>(`/interviews/${interviewId}/next-question`);
    return data;
  },
  getStatus: async (interviewId: string): Promise<InterviewStatus> => {
    const { data } = await api.get<InterviewStatus>(`/interviews/${interviewId}/status`);
    return data;
  },
  getReport: async (interviewId: string): Promise<InterviewReport> => {
    const { data } = await api.get<InterviewReport>(`/interviews/${interviewId}/report`);
    return data;
  },
  downloadPdf: async (interviewId: string): Promise<Blob> => {
    const { data } = await api.get(`/interviews/${interviewId}/report/pdf`, {
      responseType: 'blob',
    });
    return data;
  },
};

export const analyticsService = {
  getDashboard: async (): Promise<DashboardAnalytics> => {
    const { data } = await api.get<DashboardAnalytics>('/analytics/dashboard');
    return data;
  },
  getPerformance: async (): Promise<PerformanceAnalytics> => {
    const { data } = await api.get<PerformanceAnalytics>('/analytics/performance');
    return data;
  },
};
