import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { Renderer } from './Renderer'
import type { A2UIPayload } from './types'

const minimalPayload: A2UIPayload = {
  a2ui_version: '0.8',
  surfaceId: 's',
  surfaceUpdate: {
    components: [
      { id: 'root', component: { Column: { children: ['child'] } } },
      { id: 'child', component: { Text: { text: 'hello world' } } },
    ],
  },
  dataModelUpdate: {},
  beginRendering: { surfaceId: 's', root: 'root' },
}

describe('Renderer', () => {
  it('renders unknown component type as placeholder', () => {
    const unknownPayload: A2UIPayload = {
      ...minimalPayload,
      surfaceUpdate: {
        components: [
          { id: 'root', component: { Column: { children: ['mystery'] } } },
          // @ts-expect-error – intentionally unknown type for this test
          { id: 'mystery', component: { UnknownWidget: { foo: 'bar' } } },
        ],
      },
    }
    render(<Renderer payload={unknownPayload} onSubmit={() => {}} />)
    const placeholders = screen.getAllByText(/não suportado/i)
    expect(placeholders.length).toBeGreaterThanOrEqual(1)
  })

  it('handles missing root gracefully', () => {
    const bad: A2UIPayload = { ...minimalPayload, beginRendering: { surfaceId: 's', root: 'ghost' } }
    render(<Renderer payload={bad} onSubmit={() => {}} />)
    expect(screen.getByText(/root/i)).toBeInTheDocument()
  })

  it('renders without throwing on cyclic payload (depth guard verified once Task 9 widgets land)', () => {
    const cyclic: A2UIPayload = {
      a2ui_version: '0.8',
      surfaceId: 'c',
      surfaceUpdate: {
        components: [
          { id: 'a', component: { Column: { children: ['b'] } } },
          { id: 'b', component: { Column: { children: ['a'] } } },
        ],
      },
      dataModelUpdate: {},
      beginRendering: { surfaceId: 'c', root: 'a' },
    }
    // should render without throwing
    render(<Renderer payload={cyclic} onSubmit={() => {}} />)
  })
})
