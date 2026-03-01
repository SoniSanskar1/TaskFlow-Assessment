import { ApiError } from '../api/apiClient'

export type AlertContent = {
  title: string
  reason: string
  code?: string
}

export function buildAlertContent(err: Error): AlertContent {
  if (err instanceof ApiError) {
    if (err.code === 'INVARIANT_VIOLATION') {
      return { title: 'Action blocked', reason: err.message, code: err.code }
    }
    if (err.code === 'INVALID_STATE_TRANSITION') {
      return { title: 'Invalid status change', reason: err.message, code: err.code }
    }
    if (err.code === 'CONFLICT') {
      return { title: 'Request conflict', reason: err.message, code: err.code }
    }
    if (err.code === 'NOT_FOUND') {
      return { title: 'Item not found', reason: err.message, code: err.code }
    }
    if (err.code === 'VALIDATION_ERROR') {
      return { title: 'Validation failed', reason: err.message, code: err.code }
    }
    return { title: 'Request failed', reason: err.message, code: err.code }
  }

  const msg = err.message
  if (msg.toLowerCase().includes('failed to fetch') || msg.toLowerCase().includes('network')) {
    return {
      title: 'Network error',
      reason: 'Could not reach the server. Check your connection and try again.'
    }
  }

  return { title: 'Unexpected error', reason: msg }
}
