import {
  BicepsFlexed,
  Flame,
  Mail,
  Palette,
  Plus,
  Save,
  Scale,
  Search,
  Trash2,
  Wallet,
} from 'lucide-react'
import { useState, type ReactNode } from 'react'

import { Logo } from '@/components/layout/Logo'
import { ThemeSelector } from '@/components/theme/ThemeSelector'
import { ThemeToggle } from '@/components/theme/ThemeToggle'
import { Alert } from '@/components/ui/Alert'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { EmptyState } from '@/components/ui/EmptyState'
import { Input } from '@/components/ui/Input'
import { Modal } from '@/components/ui/Modal'
import { PasswordInput } from '@/components/ui/PasswordInput'
import { ProgressBar } from '@/components/ui/ProgressBar'
import { Select } from '@/components/ui/Select'
import { Skeleton } from '@/components/ui/Skeleton'
import { Spinner } from '@/components/ui/Spinner'
import { StatCard } from '@/components/ui/StatCard'
import { Tabs } from '@/components/ui/Tabs'
import { useDocumentTitle } from '@/hooks/useDocumentTitle'
import { useToast } from '@/hooks/useToast'

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <Card>
      <CardHeader title={title} />
      <CardContent>{children}</CardContent>
    </Card>
  )
}

/**
 * Development-only gallery of the design-system components (route /dev/components).
 * The numbers below are illustrative samples, not user data; the route is not built
 * into production bundles.
 */
export default function ComponentsPage() {
  useDocumentTitle('Components')
  const toast = useToast()
  const [modalOpen, setModalOpen] = useState(false)

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <Logo />
          <Badge tone="warning" icon={Palette}>
            Development only
          </Badge>
        </div>
        <ThemeToggle />
      </header>
      <div>
        <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">Design system</h1>
        <p className="mt-1.5 text-muted">
          Reusable components in <code className="text-sm">src/components/ui</code>. Sample values
          only.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Section title="Buttons">
          <div className="flex flex-wrap gap-2">
            <Button icon={Plus}>Primary</Button>
            <Button variant="secondary">Secondary</Button>
            <Button variant="outline" icon={Save}>
              Outline
            </Button>
            <Button variant="ghost">Ghost</Button>
            <Button variant="danger" icon={Trash2}>
              Danger
            </Button>
          </div>
          <div className="mt-4 flex flex-wrap items-center gap-2">
            <Button size="sm">Small</Button>
            <Button size="lg">Large</Button>
            <Button loading>Saving</Button>
            <Button disabled variant="outline">
              Disabled
            </Button>
            <Button size="icon" variant="outline" icon={Search} aria-label="Search" />
          </div>
        </Section>

        <Section title="Badges, spinner and alerts">
          <div className="flex flex-wrap items-center gap-2">
            <Badge>Neutral</Badge>
            <Badge tone="brand">Vegetarian</Badge>
            <Badge tone="info">Estimate</Badge>
            <Badge tone="warning">Over budget</Badge>
            <Badge tone="danger">Allergen</Badge>
            <Spinner label="Loading example" />
          </div>
          <div className="mt-4 space-y-3">
            <Alert tone="info" title="Prices are estimates">
              Edit any price to match your local market.
            </Alert>
            <Alert tone="warning">Protein is 12 g short of the target within this budget.</Alert>
          </div>
        </Section>

        <Section title="Form controls">
          <div className="grid gap-4 sm:grid-cols-2">
            <Input label="Email" type="email" icon={Mail} placeholder="you@example.com" />
            <Input label="Weight" inputMode="decimal" defaultValue="61.5" trailing="kg" />
            <Input label="Daily budget" hint="In rupees per day" defaultValue="150" required />
            <Input label="Age" defaultValue="9" error="Age must be between 13 and 100" />
            <PasswordInput label="Password" defaultValue="correct horse" />
            <Select
              label="Diet type"
              defaultValue="vegetarian"
              options={[
                { value: 'vegetarian', label: 'Vegetarian' },
                { value: 'eggetarian', label: 'Eggetarian' },
                { value: 'non_vegetarian', label: 'Non-vegetarian' },
                { value: 'vegan', label: 'Vegan' },
              ]}
            />
          </div>
        </Section>

        <Section title="Tabs, modal and toasts">
          <Tabs
            label="Example tabs"
            items={[
              {
                id: 'day',
                label: 'Day',
                content: <p className="text-sm text-muted">Daily view.</p>,
              },
              {
                id: 'week',
                label: 'Week',
                content: <p className="text-sm text-muted">Weekly view.</p>,
              },
              {
                id: 'month',
                label: 'Month',
                content: <p className="text-sm text-muted">Monthly view.</p>,
              },
            ]}
          />
          <div className="mt-6 flex flex-wrap gap-2">
            <Button variant="outline" onClick={() => setModalOpen(true)}>
              Open modal
            </Button>
            <Button variant="outline" onClick={() => toast.success('Plan saved')}>
              Success toast
            </Button>
            <Button
              variant="outline"
              onClick={() =>
                toast.error('Could not save', { description: 'Check your connection.' })
              }
            >
              Error toast
            </Button>
            <Button variant="outline" onClick={() => toast.info('Prices updated')}>
              Info toast
            </Button>
          </div>
        </Section>

        <Section title="Progress bars">
          <div className="space-y-4">
            <ProgressBar label="Calories" value={1450} max={2200} valueLabel="1,450 / 2,200 kcal" />
            <ProgressBar
              label="Protein"
              value={62}
              max={100}
              valueLabel="62 / 100 g"
              tone="protein"
            />
            <ProgressBar
              label="Carbohydrates"
              value={180}
              max={300}
              valueLabel="180 / 300 g"
              tone="carbs"
            />
            <ProgressBar
              label="Fat"
              value={70}
              max={60}
              valueLabel="70 / 60 g (over)"
              tone="danger"
            />
          </div>
        </Section>

        <Section title="Skeleton and empty state">
          <div className="space-y-2" aria-hidden>
            <Skeleton className="h-4 w-2/3" />
            <Skeleton className="h-4 w-1/2" />
            <Skeleton className="h-24 w-full" />
          </div>
          <EmptyState
            as="h3"
            title="No meals logged today"
            description="Add your breakfast to start tracking."
            action={<Button icon={Plus}>Add food</Button>}
            className="py-8"
          />
        </Section>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Calories"
          value="1,450"
          unit="kcal"
          icon={Flame}
          hint="of 2,200 kcal target"
        >
          <ProgressBar label="Calories" value={1450} max={2200} hideLabel size="sm" />
        </StatCard>
        <StatCard
          label="Protein"
          value="62"
          unit="g"
          icon={BicepsFlexed}
          tone="protein"
          hint="of 100 g"
        />
        <StatCard
          label="Spent today"
          value="₹118"
          icon={Wallet}
          tone="carbs"
          hint="Estimated cost"
        />
        <StatCard label="Weight" value="—" unit="kg" icon={Scale} tone="neutral" loading />
      </div>

      <Section title="Theme selector">
        <ThemeSelector className="max-w-md" />
      </Section>

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Replace paneer?"
        description="Soya chunks give similar protein for less money."
        footer={
          <>
            <Button variant="outline" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button onClick={() => setModalOpen(false)}>Replace</Button>
          </>
        }
      >
        <p className="text-sm text-muted">
          Modal dialogs trap focus, close with Escape or a backdrop click, and return focus to the
          button that opened them.
        </p>
      </Modal>
    </div>
  )
}
