export type TaskStatus = 'TODO' | 'IN_PROGRESS' | 'DONE'

export interface Project {
  id: number
  name: string
  description: string | null
  created_at: string
}

export interface Task {
  id: number
  project_id: number
  title: string
  description: string | null
  priority: number | null
  status: TaskStatus
  version: number
  created_at: string
  updated_at: string
}

export interface TaskEvent {
  id: number
  task_id: number
  from_status: TaskStatus
  to_status: TaskStatus
  reason: string | null
  created_at: string
}

export interface ApiErrorShape {
  error: string
  message: string
  details?: Record<string, unknown>
}
