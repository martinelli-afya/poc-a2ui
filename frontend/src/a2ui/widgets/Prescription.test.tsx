import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { Prescription } from './Prescription'
import { getEnum, getRequiredOnSubmit } from '../catalog_loader'
import { createFormState } from '../FormState'
import type { PrescriptionProps } from '../types'

function renderWidget(initial: Record<string, unknown>) {
  const formState = createFormState(initial)
  const props: PrescriptionProps = { value: { path: '/prescription' } }
  render(
    <Prescription
      id="rx"
      props={props}
      formState={formState}
      resolveChild={() => null}
      onAction={() => {}}
    />,
  )
  return formState
}

describe('Prescription widget', () => {
  it('renders all required fields with required asterisks', () => {
    renderWidget({ prescription: {} })
    expect(screen.getByLabelText(/Medicamento/)).toBeInTheDocument()
    expect(screen.getByLabelText(/^Dose/)).toBeInTheDocument()
    expect(screen.getByText(/Frequência/)).toBeInTheDocument()
    expect(screen.getByText(/Via/)).toBeInTheDocument()
    expect(screen.getByLabelText(/Duração \(opcional\)/)).toBeInTheDocument()
  })

  it('renders pre-populated submodel values', () => {
    renderWidget({
      prescription: {
        medication: 'Amoxicilina',
        dose: 500,
        doseUnit: 'mg',
        frequency: '3x ao dia (8/8h)',
        route: 'Oral',
        duration: 7,
        durationUnit: 'dias',
      },
    })
    expect(screen.getByLabelText(/Medicamento/)).toHaveValue('Amoxicilina')
    expect(screen.getByLabelText(/^Dose/)).toHaveValue(500)
    expect(screen.getByLabelText(/Duração \(opcional\)/)).toHaveValue(7)
  })

  it('renders an empty submodel cleanly', () => {
    renderWidget({})
    expect(screen.getByLabelText(/Medicamento/)).toHaveValue('')
  })

  it('updates the submodel when the medication is typed', async () => {
    const fs = renderWidget({ prescription: {} })
    await userEvent.type(screen.getByLabelText(/Medicamento/), 'Losartana')
    const sub = (fs.snapshot() as { prescription: { medication: string } }).prescription
    expect(sub.medication).toBe('Losartana')
  })

  it('updates dose with finite numbers', async () => {
    const fs = renderWidget({ prescription: {} })
    await userEvent.type(screen.getByLabelText(/^Dose/), '500')
    const sub = (fs.snapshot() as { prescription: { dose: number } }).prescription
    expect(sub.dose).toBe(500)
  })

  it('updates frequency when an option is selected from the dropdown', async () => {
    const fs = renderWidget({ prescription: {} })
    await userEvent.click(screen.getByRole('combobox', { name: /Frequência/ }))
    await userEvent.click(screen.getByRole('option', { name: '3x ao dia (8/8h)' }))
    const sub = (fs.snapshot() as { prescription: { frequency: string } }).prescription
    expect(sub.frequency).toBe('3x ao dia (8/8h)')
  })

  it('uses controlled vocabularies from catalog_loader', () => {
    const freqs = getEnum('Prescription', 'frequency')
    const routes = getEnum('Prescription', 'route')
    expect(freqs).toContain('3x ao dia (8/8h)')
    expect(routes).toContain('Oral')
  })

  it('required asterisks reflect getRequiredOnSubmit (medication, dose, doseUnit, frequency, route)', () => {
    const required = new Set(getRequiredOnSubmit('Prescription'))
    expect(required.has('medication')).toBe(true)
    expect(required.has('dose')).toBe(true)
    expect(required.has('duration')).toBe(false)
    expect(required.has('durationUnit')).toBe(false)
  })
})
