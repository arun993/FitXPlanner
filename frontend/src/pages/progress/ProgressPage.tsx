import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { CheckInForm } from '@/components/progress/CheckInForm'
import { CompareCard } from '@/components/progress/CompareCard'
import { GoalCard } from '@/components/progress/GoalCard'
import { HistoryList } from '@/components/progress/HistoryList'
import { PeriodSummaries } from '@/components/progress/PeriodSummaries'
import { ProgressChart } from '@/components/progress/ProgressChart'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { Modal } from '@/components/ui/Modal'
import { PageHeader } from '@/components/ui/PageHeader'
import { Skeleton } from '@/components/ui/Skeleton'
import { useToast } from '@/hooks/useToast'
import { longDay, todayLocal } from '@/lib/dates'
import { formatNumber } from '@/lib/format'
import { newCheckIn, recordValues } from '@/lib/progress'
import {
  BODY_ANALYSIS_QUERY_KEY,
  DIARY_QUERY_KEY,
  DIET_QUERY_KEY,
  PROFILE_QUERY_KEY,
  PROGRESS_QUERY_KEY,
} from '@/lib/queryKeys'
import { getProfile } from '@/services/profile'
import {
  addCheckIn,
  deleteCheckIn,
  getProgressHistory,
  getProgressSummary,
  updateCheckIn,
} from '@/services/progress'
import type { ProgressInput, ProgressRecord, SavedProgressRecord } from '@/types/api'

export default function ProgressPage() {
  const today = todayLocal()
  const queryClient = useQueryClient()
  const toast = useToast()
  const [editing, setEditing] = useState<ProgressRecord | null>(null)
  const [deleting, setDeleting] = useState<ProgressRecord | null>(null)
  // A new form after each save, so it starts again from the latest weight.
  const [formKey, setFormKey] = useState(0)

  const history = useQuery({
    queryKey: [...PROGRESS_QUERY_KEY, 'history'],
    queryFn: ({ signal }) => getProgressHistory(signal),
  })
  const summary = useQuery({
    queryKey: [...PROGRESS_QUERY_KEY, 'summary', today],
    queryFn: ({ signal }) => getProgressSummary(today, signal),
  })
  const profile = useQuery({
    queryKey: PROFILE_QUERY_KEY,
    queryFn: ({ signal }) => getProfile(signal),
  })

  async function refresh(profileChanged: boolean) {
    const keys: (readonly string[])[] = [PROGRESS_QUERY_KEY]
    // The profile's weight, and so the targets, the plans' "outdated" flag and the diary's
    // targets, follow the newest check-in.
    if (profileChanged) {
      keys.push(PROFILE_QUERY_KEY, BODY_ANALYSIS_QUERY_KEY, DIET_QUERY_KEY, DIARY_QUERY_KEY)
    }
    await Promise.all(keys.map((queryKey) => queryClient.invalidateQueries({ queryKey })))
  }

  function saved(record: SavedProgressRecord, verb: string) {
    toast.success(`Check-in ${verb} for ${longDay(record.recorded_on)}`, {
      description: record.profile_updated
        ? `Your profile weight is now ${formatNumber(record.weight_kg)} kg, and your targets follow it.`
        : undefined,
    })
  }

  async function add(input: ProgressInput) {
    const record = await addCheckIn(input)
    await refresh(record.profile_updated)
    saved(record, 'saved')
    setFormKey((key) => key + 1)
  }

  async function update(input: ProgressInput) {
    if (!editing) return
    const record = await updateCheckIn(editing.id, input)
    await refresh(record.profile_updated)
    saved(record, 'updated')
    setEditing(null)
  }

  const remove = useMutation({
    mutationFn: (record: ProgressRecord) => deleteCheckIn(record.id),
    onSuccess: async (_, record) => {
      await refresh(true)
      toast.success(`Deleted the check-in of ${longDay(record.recorded_on)}`)
      setDeleting(null)
    },
  })

  const records = history.data?.items ?? []
  const latest = records.at(-1)
  const latestWeight = latest?.weight_kg ?? profile.data?.current_weight_kg ?? null
  const isNewest = deleting !== null && deleting.id === latest?.id && records.length > 1

  return (
    <>
      <PageHeader
        title="Progress Tracker"
        description="Record your weight and measurements, and see how they change towards your goal."
      />

      <div className="grid gap-6 lg:grid-cols-2 lg:items-start">
        <div className="space-y-6">
          {summary.isPending && <Skeleton className="h-48 w-full" />}
          {summary.isError && <Alert tone="danger">{summary.error.message}</Alert>}
          {summary.data && <GoalCard goal={summary.data.goal} />}

          <Card>
            <CardHeader
              title="New check-in"
              description="One a day. Your newest check-in also updates the weight in your profile, so your calorie targets follow it."
            />
            <CardContent className="pt-3">
              {history.isPending || profile.isPending ? (
                <Skeleton className="h-64 w-full" />
              ) : (
                <CheckInForm
                  key={formKey}
                  defaultValues={newCheckIn(latestWeight, today)}
                  submitLabel="Save check-in"
                  onSubmit={add}
                />
              )}
            </CardContent>
          </Card>
        </div>

        <div className="space-y-6">
          {history.isError && <Alert tone="danger">{history.error.message}</Alert>}
          {history.data && (
            <ProgressChart
              records={records}
              targetWeight={profile.data?.target_weight_kg ?? null}
            />
          )}
          <CompareCard records={records} />
        </div>
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-2 lg:items-start">
        {summary.data && <PeriodSummaries summary={summary.data} />}
        <HistoryList records={records} onEdit={setEditing} onDelete={setDeleting} />
      </div>

      <Modal
        open={editing !== null}
        onClose={() => setEditing(null)}
        title="Change check-in"
        description={editing ? longDay(editing.recorded_on) : undefined}
      >
        {editing && (
          <CheckInForm
            key={editing.id}
            defaultValues={recordValues(editing)}
            submitLabel="Save changes"
            onSubmit={update}
            onCancel={() => setEditing(null)}
          />
        )}
      </Modal>

      <Modal
        open={deleting !== null}
        onClose={() => setDeleting(null)}
        title={`Delete the check-in of ${deleting ? longDay(deleting.recorded_on) : ''}?`}
        description={
          isNewest
            ? 'It is your newest check-in, so your profile goes back to the weight of the one before it.'
            : 'Its weight and measurements are removed from your history.'
        }
        size="sm"
        footer={
          <>
            <Button variant="ghost" onClick={() => setDeleting(null)}>
              Cancel
            </Button>
            <Button
              variant="danger"
              loading={remove.isPending}
              onClick={() => deleting && remove.mutate(deleting)}
            >
              Delete
            </Button>
          </>
        }
      >
        {remove.isError && <Alert tone="danger">{remove.error.message}</Alert>}
      </Modal>
    </>
  )
}
