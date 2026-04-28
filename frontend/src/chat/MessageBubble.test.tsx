import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { MessageBubble } from './MessageBubble'

describe('MessageBubble', () => {
  it('renders user text', () => {
    render(<MessageBubble message={{ id: 'test-1', kind: 'text', role: 'user', content: 'olá' }} />)
    expect(screen.getByText('olá')).toBeInTheDocument()
  })

  it('renders assistant text', () => {
    render(<MessageBubble message={{ id: 'test-2', kind: 'text', role: 'assistant', content: 'oi doutor' }} />)
    expect(screen.getByText('oi doutor')).toBeInTheDocument()
  })

  it('shows retry button on error', async () => {
    const onRetry = vi.fn()
    render(<MessageBubble message={{ id: 'test-3', kind: 'text', role: 'user', content: 'falha', status: 'error' }} onRetry={onRetry} />)
    const btn = screen.getByRole('button', { name: /tentar de novo/i })
    await userEvent.click(btn)
    expect(onRetry).toHaveBeenCalledOnce()
  })

  it('renders A2UI placeholder for now', () => {
    render(<MessageBubble message={{ id: 'test-4', kind: 'a2ui', role: 'assistant', payload: {} }} />)
    expect(screen.getByText(/A2UI form/)).toBeInTheDocument()
  })
})
