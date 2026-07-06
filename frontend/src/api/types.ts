export interface DashboardHomeStats {
  total_internships: number;
  today_internships: number;
  this_week_internships: number;
  total_companies: number;
  total_recruiters: number;
  notifications_sent: number;
  pending_notifications: number;
  avg_opportunity_score: number;
  avg_confidence_score: number;
  system_health: string;
  scheduler_status: string;
  linkedin_session_status: string;
}

export interface PaginatedResponse<T> {
  total: number;
  page: number;
  size: number;
  items: T[];
}

export interface Internship {
  id: string;
  title: string;
  location?: string;
  status: string;
  opportunity_score?: number;
  confidence_score?: number;
  short_summary?: string;
  category?: string;
  work_mode?: string;
  created_at: string;
  company_name?: string;
  recruiter_name?: string;
}

export interface InternshipDetail extends Internship {
  apply_link?: string;
  linkedin_url?: string;
  required_skills?: string;
  preferred_skills?: string;
  technology_stack?: string;
  experience_level?: string;
  reasoning_summary?: string;
  notification_history: any[];
}

export interface Company {
  id: string;
  name: string;
  linkedin_url?: string;
  internship_count: number;
  recruiter_count: number;
}

export interface Recruiter {
  id: string;
  name: string;
  linkedin_profile_url: string;
  current_role?: string;
  company_name?: string;
}

export interface Analytics {
  daily_discoveries: Record<string, number>;
  weekly_discoveries: Record<string, number>;
  monthly_discoveries: Record<string, number>;
  top_companies: any[];
  work_mode_distribution: Record<string, number>;
  opportunity_score_distribution: Record<string, number>;
}
