import { describe, expect, it } from 'vitest'
import {
  cleanValidationMessage,
  getFieldFromLoc,
  mapApiValidationErrors,
  validatePriorityValue
} from './formUtils'

describe('formUtils', () => {
  it('extracts field name from list-like location', () => {
    expect(getFieldFromLoc(['body', 'priority'])).toBe('priority')
  })

  it('normalizes integer error message for priority', () => {
    expect(cleanValidationMessage('priority', { msg: 'Input should be a valid integer', type: 'int_type' })).toBe(
      'Priority must be a whole number'
    )
  })

  it('validates priority range', () => {
    expect(validatePriorityValue(6)).toBe('Priority must be between 1 and 5')
    expect(validatePriorityValue(3)).toBeUndefined()
  })

  it('maps backend validation items to field errors and form-level flag', () => {
    const rawErrors = [
      { loc: ['title'], msg: 'Field required', type: 'missing' },
      { loc: ['unknown_field'], msg: 'Unknown issue' }
    ]

    const mapped = mapApiValidationErrors(rawErrors, ['title', 'description', 'priority'])
    expect(mapped.fields).toEqual([{ name: 'title', errors: ['Title is required'] }])
    expect(mapped.hasFormError).toBe(true)
  })
})
