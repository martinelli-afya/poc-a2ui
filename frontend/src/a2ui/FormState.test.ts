import { describe, expect, it } from 'vitest'
import { createFormState } from './FormState'

describe('FormState', () => {
  it('initializes with the dataModelUpdate', () => {
    const fs = createFormState({ queixa: '', idade: null })
    expect(fs.get('/queixa')).toBe('')
    expect(fs.get('/idade')).toBe(null)
  })

  it('updates a value by path', () => {
    const fs = createFormState({ queixa: '' })
    fs.set('/queixa', 'dor torácica')
    expect(fs.get('/queixa')).toBe('dor torácica')
  })

  it('snapshot returns the entire data model', () => {
    const fs = createFormState({ a: 1, b: 2 })
    fs.set('/a', 10)
    expect(fs.snapshot()).toEqual({ a: 10, b: 2 })
  })

  it('validates required fields', () => {
    const fs = createFormState({ queixa: '', idade: null })
    expect(fs.validateRequired(['/queixa', '/idade'])).toEqual(['/queixa', '/idade'])
    fs.set('/queixa', 'dor')
    fs.set('/idade', 50)
    expect(fs.validateRequired(['/queixa', '/idade'])).toEqual([])
  })

  it('subscribes to changes', () => {
    const fs = createFormState({ a: 0 })
    let count = 0
    fs.subscribe(() => count++)
    fs.set('/a', 1)
    fs.set('/a', 2)
    expect(count).toBe(2)
  })

  it('treats empty arrays and empty strings as missing for required', () => {
    const fs = createFormState({ a: '', b: [] })
    expect(fs.validateRequired(['/a', '/b'])).toEqual(['/a', '/b'])
  })

  it('reads a value at a nested path', () => {
    const fs = createFormState({ prescription: { medication: 'Amox', dose: 500 } })
    expect(fs.get('/prescription/medication')).toBe('Amox')
    expect(fs.get('/prescription/dose')).toBe(500)
  })

  it('returns undefined for a missing nested leaf', () => {
    const fs = createFormState({ prescription: { medication: 'Amox' } })
    expect(fs.get('/prescription/foo')).toBeUndefined()
  })

  it('writes to a nested path immutably', () => {
    const fs = createFormState({ prescription: { medication: 'Amox', dose: 500 } })
    fs.set('/prescription/dose', 750)
    expect(fs.get('/prescription/dose')).toBe(750)
    expect(fs.get('/prescription/medication')).toBe('Amox')
  })

  it('creates intermediate objects when writing to a fresh nested path', () => {
    const fs = createFormState({})
    fs.set('/prescription/medication', 'Amox')
    expect(fs.get('/prescription/medication')).toBe('Amox')
    expect(fs.snapshot()).toEqual({ prescription: { medication: 'Amox' } })
  })

  it('reading a top-level path returns the entire sub-object', () => {
    const fs = createFormState({ prescription: { medication: 'Amox', dose: 500 } })
    expect(fs.get('/prescription')).toEqual({ medication: 'Amox', dose: 500 })
  })

  it('writes a whole sub-object at a top-level path', () => {
    const fs = createFormState({ prescription: { medication: 'old' } })
    fs.set('/prescription', { medication: 'new', dose: 250 })
    expect(fs.snapshot().prescription).toEqual({ medication: 'new', dose: 250 })
  })

  it('snapshot returns a shallow copy that does not leak sub-object mutations', () => {
    const fs = createFormState({ prescription: { medication: 'Amox' } })
    const snap = fs.snapshot()
    fs.set('/prescription/medication', 'Other')
    // Snapshot taken BEFORE the set should still see the old value.
    expect((snap.prescription as { medication: string }).medication).toBe('Amox')
  })

  it('preserves untouched siblings when writing to a nested path', () => {
    const fs = createFormState({
      prescription: { medication: 'Amox', dose: 500 },
      other: { kept: true },
    })
    fs.set('/prescription/dose', 750)
    expect(fs.snapshot().other).toEqual({ kept: true })
  })

  it('overwrites a non-object intermediate when forced to', () => {
    // Documenta o comportamento: a invariante "intermediários são dicts" é
    // mantida pelo backend (_resolve_path rejeita estruturas quebradas).
    // Se ainda assim chegar um intermediário escalar/array, setByPath
    // silenciosamente substitui por {}.
    const fs = createFormState({ prescription: 'amox' })
    fs.set('/prescription/medication', 'Losartana')
    expect(fs.snapshot()).toEqual({ prescription: { medication: 'Losartana' } })
  })
})
