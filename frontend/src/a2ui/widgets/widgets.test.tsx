import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { Renderer } from '../Renderer'
import type { A2UIPayload } from '../types'
import { CATALOG } from '../catalog'
import { ALLOWED_COMPONENT_TYPES } from '../catalog_loader'

describe('catalog completeness', () => {
  it.each(ALLOWED_COMPONENT_TYPES)('catalog has widget for %s', (type) => {
    expect(CATALOG[type]).toBeDefined()
  })
})

describe('full form render and submission', () => {
  const payload: A2UIPayload = {
    a2ui_version: '0.8',
    surfaceId: 'anam-1',
    surfaceUpdate: {
      components: [
        { id: 'root', component: { Column: { children: ['title', 'queixa', 'idade', 'sexo', 'submit'] } } },
        { id: 'title', component: { Text: { text: 'Anamnese', variant: 'heading' } } },
        { id: 'queixa', component: { TextField: { label: 'Queixa', value: { path: '/queixa' }, multiline: true, required: true } } },
        { id: 'idade', component: { NumberInput: { label: 'Idade', value: { path: '/idade' } } } },
        { id: 'sexo', component: { RadioGroup: { label: 'Sexo', value: { path: '/sexo' }, options: [{ value: 'M', label: 'Masc' }, { value: 'F', label: 'Fem' }] } } },
        { id: 'submit', component: { Button: { child: 'submit-label', action: { name: 'submit_form' } } } },
        { id: 'submit-label', component: { Text: { text: 'Enviar' } } },
      ],
    },
    dataModelUpdate: { queixa: '', idade: null, sexo: null },
    beginRendering: { surfaceId: 'anam-1', root: 'root' },
  }

  it('renders all widget types', () => {
    render(<Renderer payload={payload} onSubmit={() => {}} />)
    expect(screen.getByText('Anamnese')).toBeInTheDocument()
    expect(screen.getByLabelText(/Queixa/)).toBeInTheDocument()
    expect(screen.getByLabelText(/Idade/)).toBeInTheDocument()
    expect(screen.getByText(/Sexo/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Enviar' })).toBeInTheDocument()
  })

  it('captures values and emits on submit', async () => {
    const onSubmit = vi.fn()
    render(<Renderer payload={payload} onSubmit={onSubmit} />)

    const queixa = screen.getByLabelText(/Queixa/)
    await userEvent.type(queixa, 'dor torácica')

    const idade = screen.getByLabelText(/Idade/)
    await userEvent.type(idade, '58')

    // base-ui RadioGroupItem renders a <span> + hidden <input>; use getByRole('radio')
    await userEvent.click(screen.getByRole('radio', { name: 'Masc' }))

    await userEvent.click(screen.getByRole('button', { name: 'Enviar' }))

    expect(onSubmit).toHaveBeenCalledOnce()
    const [actionName, dataModel] = onSubmit.mock.calls[0]
    expect(actionName).toBe('submit_form')
    expect(dataModel.queixa).toBe('dor torácica')
    expect(dataModel.idade).toBe(58)
    expect(dataModel.sexo).toBe('M')
  })
})

describe('Prescription rendering through Renderer', () => {
  const payload: A2UIPayload = {
    a2ui_version: '0.8',
    surfaceId: 'rx-1',
    surfaceUpdate: {
      components: [
        { id: 'root', component: { Column: { children: ['rx', 'submit'] } } },
        { id: 'rx', component: { Prescription: { value: { path: '/prescription' } } } },
        { id: 'submit', component: { Button: { child: 'lbl', action: { name: 'submit_form' } } } },
        { id: 'lbl', component: { Text: { text: 'Salvar' } } },
      ],
    },
    dataModelUpdate: {
      prescription: {
        medication: 'Amoxicilina',
        dose: 500, doseUnit: 'mg',
        frequency: '3x ao dia (8/8h)',
        route: 'Oral',
        duration: 7, durationUnit: 'dias',
      },
    },
    beginRendering: { surfaceId: 'rx-1', root: 'root' },
  }

  it('renders the Prescription widget without falling into the placeholder', () => {
    render(<Renderer payload={payload} onSubmit={() => {}} />)
    expect(screen.getByLabelText(/Medicamento/)).toHaveValue('Amoxicilina')
    expect(screen.getByText(/Prescrição médica/)).toBeInTheDocument()
    // Sanity: o placeholder vermelho de "componente desconhecido" não está presente
    expect(screen.queryByText(/não suportado nesta versão/)).not.toBeInTheDocument()
  })

  it('emits the full sub-object on submit', async () => {
    const onSubmit = vi.fn()
    render(<Renderer payload={payload} onSubmit={onSubmit} />)
    await userEvent.click(screen.getByRole('button', { name: 'Salvar' }))
    expect(onSubmit).toHaveBeenCalledOnce()
    const [actionName, dataModel] = onSubmit.mock.calls[0]
    expect(actionName).toBe('submit_form')
    expect(dataModel).toEqual({
      prescription: {
        medication: 'Amoxicilina',
        dose: 500, doseUnit: 'mg',
        frequency: '3x ao dia (8/8h)',
        route: 'Oral',
        duration: 7, durationUnit: 'dias',
      },
    })
  })
})
