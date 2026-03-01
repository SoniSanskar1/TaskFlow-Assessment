export type BackendValidationItem = {
  loc?: unknown
  msg?: string
  type?: string
}

export function getFieldFromLoc(loc: unknown): string | undefined {
  if (Array.isArray(loc) && loc.length > 0) {
    const last = loc[loc.length - 1]
    if (typeof last === 'string' || typeof last === 'number') return String(last)
  }

  if (loc && typeof loc === 'object') {
    const keys = Object.keys(loc as Record<string, unknown>)
    if (keys.length > 0) return keys[0]
  }

  if (typeof loc === 'string') return loc
  return undefined
}

export function cleanValidationMessage(field: string | undefined, item: BackendValidationItem): string {
  const rawMessage = item.msg ?? 'Invalid value'
  const rawType = item.type ?? ''
  const lowerMessage = rawMessage.toLowerCase()
  const lowerType = rawType.toLowerCase()

  if (field === 'priority') {
    if (lowerType.includes('int') || lowerMessage.includes('integer') || lowerMessage.includes('valid integer')) {
      return 'Priority must be a whole number'
    }
  }

  if (field === 'title') {
    if (lowerType.includes('missing') || lowerMessage.includes('required') || lowerMessage.includes('field required')) {
      return 'Title is required'
    }
  }

  if (field === 'name') {
    if (lowerType.includes('missing') || lowerMessage.includes('required') || lowerMessage.includes('field required')) {
      return 'Name is required'
    }
  }

  return rawMessage
}

export function validatePriorityValue(value: number | null | undefined): string | undefined {
  if (value == null) return undefined
  if (!Number.isFinite(value) || !Number.isInteger(value)) {
    return 'Priority must be a whole number'
  }
  if (value < 1 || value > 5) {
    return 'Priority must be between 1 and 5'
  }
  return undefined
}

export function mapApiValidationErrors(
  errorsRaw: unknown,
  allowedFields: ReadonlyArray<string>
): { fields: { name: string; errors: string[] }[]; hasFormError: boolean } {
  const fields: { name: string; errors: string[] }[] = []
  let hasFormError = false

  if (!Array.isArray(errorsRaw)) {
    return { fields, hasFormError }
  }

  for (const rawItem of errorsRaw) {
    if (!rawItem || typeof rawItem !== 'object') continue
    const item = rawItem as BackendValidationItem
    const field = getFieldFromLoc(item.loc)
    const message = cleanValidationMessage(field, item)

    if (field && allowedFields.includes(field)) {
      fields.push({ name: field, errors: [message] })
    } else {
      hasFormError = true
    }
  }

  return { fields, hasFormError }
}
