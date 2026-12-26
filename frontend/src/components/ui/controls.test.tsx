import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createRef } from 'react'
import { describe, expect, it, vi } from 'vitest'

import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { PasswordInput } from '@/components/ui/PasswordInput'
import { ProgressBar } from '@/components/ui/ProgressBar'
import { Select } from '@/components/ui/Select'

describe('Button', () => {
  it('never submits a form unless asked to', () => {
    render(<Button>Save</Button>)
    expect(screen.getByRole('button', { name: 'Save' })).toHaveAttribute('type', 'button')
  })

  it('is disabled and busy while loading', async () => {
    const onClick = vi.fn()
    render(
      <Button loading onClick={onClick}>
        Save
      </Button>,
    )
    const button = screen.getByRole('button', { name: 'Save' })

    expect(button).toBeDisabled()
    expect(button).toHaveAttribute('aria-busy', 'true')
    await userEvent.click(button)
    expect(onClick).not.toHaveBeenCalled()
  })
})

describe('Input', () => {
  it('connects the label and hint to the input', () => {
    render(<Input label="Daily budget" hint="In rupees per day" />)
    const input = screen.getByLabelText('Daily budget')

    expect(input).toHaveAccessibleDescription('In rupees per day')
    expect(input).not.toHaveAttribute('aria-invalid')
  })

  it('shows the error instead of the hint and marks the input invalid', () => {
    render(<Input label="Age" hint="In years" error="Age must be between 13 and 100" />)
    const input = screen.getByLabelText('Age')

    expect(input).toHaveAttribute('aria-invalid', 'true')
    expect(input).toHaveAccessibleDescription('Age must be between 13 and 100')
    expect(screen.queryByText('In years')).not.toBeInTheDocument()
  })

  it('forwards its ref, as React Hook Form register() needs', () => {
    const ref = createRef<HTMLInputElement>()
    render(<Input label="Email" ref={ref} />)
    expect(ref.current).toBeInstanceOf(HTMLInputElement)
  })
})

describe('PasswordInput', () => {
  it('shows and hides the password', async () => {
    const user = userEvent.setup()
    render(<PasswordInput label="Password" />)
    const input = screen.getByLabelText('Password')
    expect(input).toHaveAttribute('type', 'password')

    await user.click(screen.getByRole('button', { name: 'Show password' }))

    expect(input).toHaveAttribute('type', 'text')
    expect(screen.getByRole('button', { name: 'Hide password' })).toHaveAttribute(
      'aria-pressed',
      'true',
    )
  })
})

describe('Select', () => {
  it('renders a labelled native select with a placeholder option', async () => {
    render(
      <Select
        label="Diet type"
        placeholder="Choose one"
        options={[
          { value: 'vegetarian', label: 'Vegetarian' },
          { value: 'vegan', label: 'Vegan' },
        ]}
      />,
    )
    const select = screen.getByRole('combobox', { name: 'Diet type' })
    expect(select).toHaveValue('')

    await userEvent.selectOptions(select, 'Vegan')
    expect(select).toHaveValue('vegan')
  })
})

describe('ProgressBar', () => {
  it('exposes its value to assistive technology', () => {
    render(<ProgressBar label="Protein" value={62} max={100} valueLabel="62 of 100 g" />)
    const bar = screen.getByRole('progressbar', { name: 'Protein' })

    expect(bar).toHaveAttribute('aria-valuenow', '62')
    expect(bar).toHaveAttribute('aria-valuemax', '100')
    expect(bar).toHaveAttribute('aria-valuetext', '62 of 100 g')
  })

  it('clamps values above the maximum', () => {
    render(<ProgressBar label="Fat" value={70} max={60} valueLabel="70 of 60 g" />)
    const bar = screen.getByRole('progressbar', { name: 'Fat' })

    expect(bar).toHaveAttribute('aria-valuenow', '60')
    expect(bar.firstElementChild).toHaveStyle({ width: '100%' })
  })
})
