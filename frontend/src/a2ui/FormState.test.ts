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
})
