import { describe, expect, it } from 'vitest'
import { ApiError } from '../api/apiClient'
import { buildAlertContent } from './alerts'

describe('buildAlertContent', () => {
  it('maps invariant violation to actionable alert', () => {
    const err = new ApiError({
      error: 'INVARIANT_VIOLATION',
      message: 'Project cannot be deleted while it has tasks not in DONE',
      details: { project_id: 1 }
    })

    expect(buildAlertContent(err)).toEqual({
      title: 'Action blocked',
      reason: 'Project cannot be deleted while it has tasks not in DONE',
      code: 'INVARIANT_VIOLATION'
    })
  })

  it('maps network-like errors to network alert', () => {
    const err = new Error('Failed to fetch')

    expect(buildAlertContent(err)).toEqual({
      title: 'Network error',
      reason: 'Could not reach the server. Check your connection and try again.'
    })
  })
})
