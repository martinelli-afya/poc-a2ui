import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { Prescription, PRESCRIPTION_FREQUENCIES, PRESCRIPTION_ROUTES } from './Prescription'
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

  it('exposes the controlled vocabularies as exports', () => {
    expect(PRESCRIPTION_FREQUENCIES.length).toBeGreaterThan(0)
    expect(PRESCRIPTION_ROUTES.length).toBeGreaterThan(0)
    expect(PRESCRIPTION_FREQUENCIES).toContain('3x ao dia (8/8h)')
    expect(PRESCRIPTION_ROUTES).toContain('Oral')
  })

  it('updates frequency when an option is selected from the dropdown', async () => {
    const fs = renderWidget({ prescription: {} })
    // shadcn Select expõe trigger como combobox.
    await userEvent.click(screen.getByRole('combobox', { name: /Frequência/ }))
    await userEvent.click(screen.getByRole('option', { name: '3x ao dia (8/8h)' }))
    const sub = (fs.snapshot() as { prescription: { frequency: string } }).prescription
    expect(sub.frequency).toBe('3x ao dia (8/8h)')
  })
})
