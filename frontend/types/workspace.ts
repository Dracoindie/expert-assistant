export type TaskStatus = "todo" | "in_progress" | "done";

export interface AuthUser {
  id: string;
  full_name: string;
  email: string;
  created_at?: string;
}

export interface Task {
  id: string;
  title: string;
  description?: string | null;
  status: TaskStatus;
  priority: "low" | "medium" | "high";
  due_date?: string | null;
  category_id?: string | null;
  owner_id: string;
  created_at: string;
  updated_at: string;
}

export interface Note {
  id: string;
  title: string;
  content: string;
  tags: string[];
  category_id?: string | null;
  owner_id: string;
  created_at: string;
  updated_at: string;
}

export interface CalendarEvent {
  id: string;
  title: string;
  description?: string | null;
  starts_at: string;
  ends_at?: string | null;
  location?: string | null;
  owner_id: string;
  created_at: string;
}
