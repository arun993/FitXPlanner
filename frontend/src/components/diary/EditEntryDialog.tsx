import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'

import { AmountField } from '@/components/diary/AmountField'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Modal } from '@/components/ui/Modal'
import { Select } from '@/components/ui/Select'
import { useDiaryRefresh } from '@/hooks/useDiaryRefresh'
import { useToast } from '@/hooks/useToast'
import { MEAL_LABELS } from '@/lib/diet'
import { amountError, amountGrams, type Amount } from '@/lib/diary'
import { updateDiaryEntry } from '@/services/diary'
import type { DiaryEntry, MealType } from '@/types/api'

interface EditEntryDialogProps {
  entry: DiaryEntry | null
  /** The meals of the day, offered for moving the entry. */
  meals: MealType[]
  onClose: () => void
}

function EditForm({
  entry,
  meals,
  onClose,
}: { entry: DiaryEntry } & Omit<EditEntryDialogProps, 'entry'>) {
  const toast = useToast()
  const refresh = useDiaryRefresh()
  const [mealType, setMealType] = useState<MealType>(entry.meal_type)
  const [amount, setAmount] = useState<Amount>({ value: String(entry.quantity_g), unit: 'g' })
  const [tried, setTried] = useState(false)
  const save = useMutation({
    mutationFn: (grams: number) =>
      updateDiaryEntry(entry.id, { meal_type: mealType, quantity_g: grams }),
    onSuccess: async (saved) => {
      await refresh()
      toast.success(`${saved.food.name} updated`)
      onClose()
    },
  })
  const options = [...new Set([...meals, entry.meal_type])].map((meal) => ({
    value: meal,
    label: MEAL_LABELS[meal],
  }))

  return (
    <form
      id="edit-entry-form"
      noValidate
      className="space-y-4"
      onSubmit={(event) => {
        event.preventDefault()
        setTried(true)
        const grams = amountGrams(entry.food, amount)
        if (!amountError(entry.food, amount) && grams !== null) save.mutate(grams)
      }}
    >
      <Select
        label="Meal"
        value={mealType}
        options={options}
        onChange={(event) => setMealType(event.target.value as MealType)}
      />
      <AmountField food={entry.food} amount={amount} onChange={setAmount} showError={tried} />
      <p className="text-xs text-muted">
        The nutrients are worked out again from the food’s values per 100 g.
      </p>
      {save.isError && <Alert tone="danger">{save.error.message}</Alert>}
      <div className="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
        <Button variant="ghost" onClick={onClose}>
          Cancel
        </Button>
        <Button type="submit" loading={save.isPending}>
          Save
        </Button>
      </div>
    </form>
  )
}

/** Change an entry's amount or move it to another meal of the same day. */
export function EditEntryDialog({ entry, meals, onClose }: EditEntryDialogProps) {
  return (
    <Modal open={entry !== null} onClose={onClose} title={`Change ${entry?.food.name ?? 'entry'}`}>
      {entry && <EditForm key={entry.id} entry={entry} meals={meals} onClose={onClose} />}
    </Modal>
  )
}
