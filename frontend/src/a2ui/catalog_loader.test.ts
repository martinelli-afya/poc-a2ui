import { describe, expect, it } from 'vitest'
import {
  catalog,
  A2UI_VERSION,
  ALLOWED_COMPONENT_TYPES,
  getDomainComponents,
  getEnum,
  getRequiredOnSubmit,
} from './catalog_loader'

describe('catalog_loader', () => {
  it('exposes A2UI_VERSION from JSON', () => {
    expect(A2UI_VERSION).toBe('0.8')
  })

  it('ALLOWED_COMPONENT_TYPES contains all 10 expected names', () => {
    const expected = [
      'Column', 'Text', 'TextField', 'NumberInput', 'Select',
      'RadioGroup', 'Checkbox', 'DateTimeInput', 'Button',
      'Prescription',
    ]
    for (const name of expected) {
      expect(ALLOWED_COMPONENT_TYPES).toContain(name)
    }
    expect(ALLOWED_COMPONENT_TYPES).toHaveLength(expected.length)
  })

  it('getDomainComponents returns only Prescription (1 domain component)', () => {
    expect(getDomainComponents()).toEqual(['Prescription'])
  })

  it('getEnum returns the frequency list', () => {
    const freqs = getEnum('Prescription', 'frequency')
    expect(freqs).toContain('3x ao dia (8/8h)')
    expect(freqs).toContain('1x ao dia')
    expect(freqs.length).toBeGreaterThan(3)
  })

  it('getEnum returns the route list', () => {
    const routes = getEnum('Prescription', 'route')
    expect(routes).toContain('Oral')
    expect(routes).toContain('Endovenosa (IV)')
  })

  it('getEnum returns the doseUnit list', () => {
    expect(getEnum('Prescription', 'doseUnit')).toContain('mg')
  })

  it('getEnum returns empty array for field without enum (medication is free text)', () => {
    expect(getEnum('Prescription', 'medication')).toEqual([])
  })

  it('getEnum does not crash on unknown component name', () => {
    expect(getEnum('NaoExiste', 'foo')).toEqual([])
  })

  it('getEnum does not crash on unknown field', () => {
    expect(getEnum('Prescription', 'nonExistentField')).toEqual([])
  })

  it('getRequiredOnSubmit returns the 5 expected fields', () => {
    const required = getRequiredOnSubmit('Prescription')
    expect(required).toEqual(['medication', 'dose', 'doseUnit', 'frequency', 'route'])
  })

  it('getRequiredOnSubmit returns empty array for primitive', () => {
    expect(getRequiredOnSubmit('TextField')).toEqual([])
  })

  it('catalog dict is exposed for direct inspection', () => {
    expect(catalog.version).toBe('0.8')
    expect(catalog.components).toHaveProperty('Prescription')
  })
})
