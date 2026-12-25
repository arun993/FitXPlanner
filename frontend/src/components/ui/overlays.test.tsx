import { act, fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useState } from 'react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { Modal } from '@/components/ui/Modal'
import { Tabs } from '@/components/ui/Tabs'
import { ToastProvider } from '@/context/ToastProvider'
import { useToast } from '@/hooks/useToast'

function ModalHarness() {
  const [open, setOpen] = useState(false)
  return (
    <>
      <button onClick={() => setOpen(true)}>Open</button>
      <Modal
        open={open}
        onClose={() => setOpen(false)}
        title="Replace paneer?"
        description="Soya chunks cost less."
      >
        <p>Modal body</p>
      </Modal>
    </>
  )
}

const dialog = () => screen.getByRole('dialog', { hidden: true })

describe('Modal', () => {
  it('opens with an accessible name and closes with the close button', async () => {
    const user = userEvent.setup()
    render(<ModalHarness />)
    expect(dialog()).not.toHaveAttribute('open')
    expect(screen.queryByText('Modal body')).not.toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Open' }))

    expect(dialog()).toHaveAttribute('open')
    expect(dialog()).toHaveAccessibleName('Replace paneer?')
    expect(dialog()).toHaveAccessibleDescription('Soya chunks cost less.')
    expect(screen.getByText('Modal body')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Close' }))
    expect(dialog()).not.toHaveAttribute('open')
  })

  it('closes on Escape (the dialog "cancel" event) and on a backdrop click', async () => {
    const user = userEvent.setup()
    render(<ModalHarness />)

    await user.click(screen.getByRole('button', { name: 'Open' }))
    fireEvent(dialog(), new Event('cancel', { cancelable: true }))
    expect(dialog()).not.toHaveAttribute('open')

    await user.click(screen.getByRole('button', { name: 'Open' }))
    await user.click(dialog())
    expect(dialog()).not.toHaveAttribute('open')
  })
})

const RANGE_TABS = [
  { id: 'day', label: 'Day', content: 'Daily view' },
  { id: 'week', label: 'Week', content: 'Weekly view' },
  { id: 'month', label: 'Month', content: 'Monthly view' },
]

describe('Tabs', () => {
  it('moves between tabs with arrow keys, Home and End', async () => {
    const user = userEvent.setup()
    render(<Tabs label="Range" items={RANGE_TABS} />)
    const tab = (name: string) => screen.getByRole('tab', { name })

    expect(tab('Day')).toHaveAttribute('aria-selected', 'true')
    expect(screen.getByRole('tabpanel')).toHaveTextContent('Daily view')

    await user.click(tab('Day'))
    await user.keyboard('{ArrowRight}')
    expect(tab('Week')).toHaveAttribute('aria-selected', 'true')
    expect(tab('Week')).toHaveFocus()
    expect(screen.getByRole('tabpanel')).toHaveTextContent('Weekly view')

    await user.keyboard('{End}')
    expect(tab('Month')).toHaveFocus()
    await user.keyboard('{ArrowRight}')
    expect(tab('Day')).toHaveFocus()
    await user.keyboard('{ArrowLeft}')
    expect(tab('Month')).toHaveFocus()
    await user.keyboard('{Home}')
    expect(tab('Day')).toHaveAttribute('aria-selected', 'true')
  })

  it('keeps only the selected tab in the Tab order', () => {
    render(<Tabs label="Range" items={RANGE_TABS} defaultValue="week" />)

    expect(screen.getByRole('tab', { name: 'Week' })).toHaveAttribute('tabindex', '0')
    expect(screen.getByRole('tab', { name: 'Day' })).toHaveAttribute('tabindex', '-1')
  })

  it('reports changes when controlled', async () => {
    const onValueChange = vi.fn()
    render(<Tabs label="Range" items={RANGE_TABS} value="day" onValueChange={onValueChange} />)

    await userEvent.click(screen.getByRole('tab', { name: 'Month' }))

    expect(onValueChange).toHaveBeenCalledWith('month')
    expect(screen.getByRole('tab', { name: 'Day' })).toHaveAttribute('aria-selected', 'true')
  })
})

function ToastTrigger() {
  const toast = useToast()
  return (
    <>
      <button onClick={() => toast.success('Plan saved', { description: 'Saved to history.' })}>
        Save
      </button>
      <button onClick={() => toast.error('Could not save')}>Fail</button>
    </>
  )
}

describe('Toasts', () => {
  afterEach(() => {
    vi.useRealTimers()
  })

  it('announces a toast and lets the user dismiss it', async () => {
    const user = userEvent.setup()
    render(
      <ToastProvider>
        <ToastTrigger />
      </ToastProvider>,
    )

    await user.click(screen.getByRole('button', { name: 'Save' }))

    const region = screen.getByRole('region', { name: 'Notifications' })
    expect(region).toHaveTextContent('Plan saved')
    expect(region).toHaveTextContent('Saved to history.')
    await user.click(screen.getByRole('button', { name: 'Dismiss notification' }))
    expect(screen.queryByText('Plan saved')).not.toBeInTheDocument()
  })

  it('closes itself after a few seconds and shows at most three at once', () => {
    vi.useFakeTimers()
    render(
      <ToastProvider>
        <ToastTrigger />
      </ToastProvider>,
    )

    for (let i = 0; i < 4; i += 1) fireEvent.click(screen.getByRole('button', { name: 'Fail' }))
    expect(screen.getAllByText('Could not save')).toHaveLength(3)

    act(() => vi.advanceTimersByTime(8000))
    expect(screen.queryByText('Could not save')).not.toBeInTheDocument()
  })
})
