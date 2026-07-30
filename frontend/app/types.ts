export interface User {
  id: number;
  username: string;
  nickname: string;
  role_level: number;
  role_name: string;
  store_id: number;
  store_name: string;
  small_team_id: number;
  small_team_name: string;
  team_id: number;
  team_name: string;
  shareholder_id: number;
  shareholder_name: string;
  boss_id: number;
  boss_name: string;
  communication_style: string;
  status: number;
}

export interface DashboardData {
  period: "day" | "week" | "month";
  scope: {
    type: string;
    id: number;
    label: string;
    name: string;
  };
  metrics: {
    new_visitors: number;
    revenue: number;
    invites: number;
    new_wechat: number;
    renewals: number;
    report_count: number;
  };
  trend: Array<{ report_date: string; revenue: number; visitors: number }>;
  customers: { total: number; priority: number; due: number };
  diagnosis: {
    id: number;
    grade: string;
    summary: string;
    details: {
      strengths: string[];
      risks: string[];
      actions: string[];
    };
  } | null;
  top_staff: Array<{ nickname: string; revenue: number }>;
}

export interface DashboardScopes {
  levels: Array<{
    type: string;
    label: string;
    options: Array<{ id: number; name: string }>;
  }>;
  default: {
    type: string;
    id: number;
    label: string;
    name: string;
  };
}

export interface DailyReport {
  id: number;
  report_date: string;
  nickname: string;
  store_name: string;
  new_visitor_count: number;
  new_deal_amount: number;
  new_upgrade_amount: number;
  invite_count: number;
  old_consume_count: number;
  old_renew_count: number;
  old_renew_amount: number;
  outreach_count: number;
  new_wechat_count: number;
  video_publish_count: number;
  douyin_review_count: number;
  meituan_review_count: number;
  note: string;
}

export interface Customer {
  id: number;
  customer_type: string;
  name: string;
  gender: string;
  age: number;
  phone_mask: string;
  region: string;
  tags: string[];
  extra_info: Record<string, string>;
  follow_up_cycle: string;
  remind_days: number;
  next_follow_up_date: string;
  last_follow_up_date: string;
  status: string;
  owner_name: string;
  store_name: string;
}

export interface CaseItem {
  id: number;
  title: string;
  customer_name: string;
  result_type: string;
  amount: number;
  content_type: string;
  content: string;
  ai_analysis: string;
  visibility: string;
  uploader_name: string;
  store_name: string;
  created_at: string;
}

export interface RankingItem {
  id: number;
  rank: number;
  nickname: string;
  store_name: string;
  value: number;
  is_me: boolean;
}

export interface NotificationItem {
  id: number;
  type: string;
  title: string;
  content: string;
  is_read: number;
  created_at: string;
}

export interface Plan {
  id: number;
  title: string;
  problem: string;
  steps: string[];
  expected_outcome: string;
  status: string;
  feedback_count: number;
  store_name: string;
  created_at: string;
}

export interface AdminUser {
  id: number;
  username: string;
  nickname: string;
  role_level: number;
  role_name: string;
  status: number;
  store_id: number;
  store_name: string;
  team_name: string;
  created_at: string;
}
