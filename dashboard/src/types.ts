export interface RequestView {
  id: string;
  short_id: string;
  label: string | null;
  center: string;
  status: string;
  status_reason: string | null;
  applicant_count: number;
  next_action: string | null;
  updated_at: string;
}

export interface TaskView {
  id: string;
  request_id: string;
  agent_id: string | null;
  kind: string;
  state: string;
  attempt: number;
  max_attempts: number;
  lease_expires_at: string | null;
  next_attempt_at: string | null;
  last_error_code: string | null;
  created_at: string;
  updated_at: string;
}

export interface AgentView {
  id: string;
  name: string;
  status: string;
  capabilities: Record<string, unknown> | null;
  last_state: string | null;
  last_heartbeat_at: string | null;
  revoked_at: string | null;
  created_at: string;
  online: boolean;
}

export interface NotificationView {
  id: string;
  kind: string;
  request_id: string | null;
  message: string;
  channel: string;
  state: string;
  acknowledged_at: string | null;
  created_at: string;
}

export interface PersonView {
  id: string;
  full_name: string;
  relationship: string;
  nationality: string;
  passport_masked: string | null;
}

export interface ApplicantView {
  id: string;
  person: PersonView;
  position: number;
  role: string;
}

export interface RequestFull {
  id: string;
  batch_id: string | null;
  label: string | null;
  center: string;
  date_preference: string | null;
  preferred_date: string | null;
  status: string;
  status_reason: string | null;
  applicant_count: number;
  applicants: ApplicantView[];
  created_at: string;
  updated_at: string;
}

export interface SightingView {
  id: string;
  center: string;
  day: string;
  at: string;
  kind: string;
  observed_at: string;
}

export interface RequestDetail {
  request: RequestFull;
  next_action: string | null;
  tasks: TaskView[];
  notifications: NotificationView[];
  latest_sightings: SightingView[];
}

export interface Overview {
  requests: {
    items: RequestView[];
    count: number;
    by_status: Record<string, number>;
  };
  tasks: {
    counts_by_state: Record<string, number>;
    open: TaskView[];
    open_count: number;
  };
  agents: {
    items: AgentView[];
    count: number;
  };
  devices: {
    items: unknown[];
    count: number;
    note: string;
  };
  notifications: {
    unread_count: number;
    recent: NotificationView[];
  };
  generated_at: string;
}
