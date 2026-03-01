import { ApiErrorShape, Project, Task, TaskEvent, TaskStatus } from './types'

export class ApiError extends Error {
  code: string
  details: Record<string, unknown> | undefined

  constructor(payload: ApiErrorShape) {
    super(payload.message)
    this.name = 'ApiError'
    this.code = payload.error
    this.details = payload.details
  }
}

const API_BASE = import.meta.env.VITE_API_BASE ?? 'http://localhost:5000'

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}

function isApiErrorShape(value: unknown): value is ApiErrorShape {
  if (!isRecord(value)) return false
  return typeof value.error === 'string' && typeof value.message === 'string'
}

async function parseJsonSafe(res: Response): Promise<unknown> {
  const text = await res.text()
  if (!text) return null
  try {
    return JSON.parse(text) as unknown
  } catch {
    return null
  }
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {})
    }
  })

  const data = await parseJsonSafe(res)

  if (!res.ok) {
    if (isApiErrorShape(data)) {
      throw new ApiError(data)
    }
    throw new Error(`Request failed: ${res.status}`)
  }

  return data as T
}

export async function listProjects(): Promise<Project[]> {
  return apiFetch<Project[]>('/api/projects')
}

export async function createProject(payload: { name: string; description?: string }): Promise<Project> {
  return apiFetch<Project>('/api/projects', { method: 'POST', body: JSON.stringify(payload) })
}

export async function getProject(projectId: number): Promise<Project> {
  return apiFetch<Project>(`/api/projects/${projectId}`)
}

export async function updateProject(
  projectId: number,
  payload: { name: string; description?: string }
): Promise<Project> {
  return apiFetch<Project>(`/api/projects/${projectId}`, { method: 'PUT', body: JSON.stringify(payload) })
}

export async function deleteProject(projectId: number): Promise<void> {
  await apiFetch<null>(`/api/projects/${projectId}`, { method: 'DELETE' })
}

export async function listProjectTasks(projectId: number): Promise<Task[]> {
  return apiFetch<Task[]>(`/api/projects/${projectId}/tasks`)
}

export async function createTask(
  projectId: number,
  payload: { title: string; description?: string; priority?: number }
): Promise<Task> {
  return apiFetch<Task>(`/api/projects/${projectId}/tasks`, { method: 'POST', body: JSON.stringify(payload) })
}

export async function getTask(taskId: number): Promise<Task> {
  return apiFetch<Task>(`/api/tasks/${taskId}`)
}

export async function updateTask(
  taskId: number,
  payload: { title?: string; description?: string; priority?: number; version: number }
): Promise<Task> {
  return apiFetch<Task>(`/api/tasks/${taskId}`, { method: 'PUT', body: JSON.stringify(payload) })
}

export async function deleteTask(taskId: number): Promise<void> {
  await apiFetch<null>(`/api/tasks/${taskId}`, { method: 'DELETE' })
}

export async function transitionTask(
  taskId: number,
  payload: { to_status: TaskStatus; reason?: string; version: number }
): Promise<Task> {
  return apiFetch<Task>(`/api/tasks/${taskId}/transition`, { method: 'POST', body: JSON.stringify(payload) })
}

export async function getTaskEvents(taskId: number): Promise<TaskEvent[]> {
  return apiFetch<TaskEvent[]>(`/api/tasks/${taskId}/events`)
}
