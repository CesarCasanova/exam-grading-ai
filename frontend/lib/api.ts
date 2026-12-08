export const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export type JobStatus = 'pending' | 'running' | 'completed' | 'failed';

/** A stored solution with its usage, as GET /v2/exams lists it. */
export interface ExamOverview {
  exam_id: string;
  filename: string;
  questions_detected: number;
  total_points: number;
  students_graded: number;
  last_graded_at: string | null;
  created_at: string;
}

/** One grading run, as GET /v2/jobs lists it. */
export interface JobSummary {
  job_id: string;
  exam_id: string;
  exam_filename: string;
  status: JobStatus;
  total: number;
  done: number;
  students: number;
  average_percentage: number | null;
  needs_review: number;
  errors: number;
  created_at: string;
}

/** What ResultsSection renders: a list of graded students plus a heading. */
export interface ResultsView {
  key: string;
  exam_id: string;
  title?: string;
  note?: string;
  total_students: number;
  results: any[];
}

export const isUnfinished = (status: JobStatus) => status === 'pending' || status === 'running';

export const toneText = (pct: number) => (pct >= 70 ? 'text-good' : pct >= 50 ? 'text-mid' : 'text-low');

export const dateFormat = new Intl.DateTimeFormat('es', { dateStyle: 'medium' });
export const dateTimeFormat = new Intl.DateTimeFormat('es', { dateStyle: 'medium', timeStyle: 'short' });
