import { Plus } from 'lucide-react'
import { useState, type FormEvent } from 'react'

import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Select } from '@/components/ui/Select'
import { useFoodCategories } from '@/hooks/useFoodCategories'
import { ALL_UNITS, costError, quantityError, UNIT_LABELS } from '@/lib/grocery'
import type { CustomGroceryItem, GroceryUnit } from '@/types/api'

interface AddItemFormProps {
  listId: number
  busy: boolean
  error: string | null
  onAdd: (item: CustomGroceryItem) => Promise<unknown>
}

/** Something to buy that is not in the plan: soap, tea, a festival sweet. */
export function AddItemForm({ listId, busy, error, onAdd }: AddItemFormProps) {
  const categories = useFoodCategories()
  const [name, setName] = useState('')
  const [quantity, setQuantity] = useState('1')
  const [unit, setUnit] = useState<GroceryUnit>('piece')
  const [category, setCategory] = useState('')
  const [cost, setCost] = useState('')
  const [tried, setTried] = useState(false)
  const errors = {
    name: name.trim() ? null : 'Enter what to buy',
    quantity: quantityError(quantity),
    cost: costError(cost),
  }
  const valid = !errors.name && !errors.quantity && !errors.cost

  async function submit(event: FormEvent) {
    event.preventDefault()
    setTried(true)
    if (!valid) return
    try {
      await onAdd({
        list_id: listId,
        name: name.trim(),
        quantity: Number(quantity),
        unit,
        category_slug: category || null,
        estimated_cost_inr: cost.trim() ? Number(cost) : null,
      })
      setName('')
      setQuantity('1')
      setCost('')
      setTried(false)
    } catch {
      // The error is shown from the mutation.
    }
  }

  const show = (message: string | null) => (tried ? (message ?? undefined) : undefined)
  return (
    <form noValidate onSubmit={submit} className="space-y-4" aria-label="Add your own item">
      <div className="grid gap-4 sm:grid-cols-2">
        <Input
          label="Item"
          placeholder="e.g. tea, soap, coriander"
          maxLength={150}
          value={name}
          error={show(errors.name)}
          onChange={(event) => setName(event.target.value)}
        />
        <Select
          label="Category"
          value={category}
          placeholder="Other"
          options={(categories.data ?? []).map((c) => ({ value: c.slug, label: c.name }))}
          onChange={(event) => setCategory(event.target.value)}
        />
      </div>
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3">
        <Input
          label="Quantity"
          inputMode="decimal"
          value={quantity}
          error={show(errors.quantity)}
          onChange={(event) => setQuantity(event.target.value)}
        />
        <Select
          label="Unit"
          value={unit}
          options={ALL_UNITS.map((value) => ({ value, label: UNIT_LABELS[value] }))}
          onChange={(event) => setUnit(event.target.value as GroceryUnit)}
        />
        <Input
          label="Your cost estimate (₹)"
          inputMode="decimal"
          placeholder="Optional"
          value={cost}
          error={show(errors.cost)}
          onChange={(event) => setCost(event.target.value)}
          containerClassName="col-span-2 sm:col-span-1"
        />
      </div>
      {error && <Alert tone="danger">{error}</Alert>}
      <Button type="submit" variant="secondary" icon={Plus} loading={busy}>
        Add to the list
      </Button>
    </form>
  )
}
