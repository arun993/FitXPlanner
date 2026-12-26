import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Bot, LoaderCircle, Send, Settings2, Sparkles, Trash2 } from 'lucide-react'
import { useEffect, useId, useRef, useState, type FormEvent, type KeyboardEvent } from 'react'

import { ChatMessageView } from '@/components/assistant/ChatMessageView'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Card, CardContent } from '@/components/ui/Card'
import { EmptyState } from '@/components/ui/EmptyState'
import { controlClasses } from '@/components/ui/field-utils'
import { Modal } from '@/components/ui/Modal'
import { PageHeader } from '@/components/ui/PageHeader'
import { Skeleton } from '@/components/ui/Skeleton'
import { useToast } from '@/hooks/useToast'
import { SUGGESTIONS } from '@/lib/assistant'
import { cn } from '@/lib/cn'
import { todayLocal } from '@/lib/dates'
import { formatNumber } from '@/lib/format'
import { ASSISTANT_QUERY_KEY } from '@/lib/queryKeys'
import {
  askAssistant,
  clearAssistantHistory,
  getAssistantHistory,
  getAssistantStatus,
} from '@/services/assistant'
import type { AssistantMessage, AssistantReply, AssistantStatus } from '@/types/api'

const STATUS_KEY = [...ASSISTANT_QUERY_KEY, 'status']
const HISTORY_KEY = [...ASSISTANT_QUERY_KEY, 'history']

function NotSetUp() {
  return (
    <Card>
      <EmptyState
        icon={Settings2}
        title="The assistant is not set up yet"
        description="It needs an AI provider. Whoever runs this FitPlanner server can turn it on by setting AI_API_KEY (and AI_BASE_URL and AI_MODEL for providers other than OpenAI) in the backend's environment and restarting it. Any OpenAI-compatible service works, including Ollama on your own computer."
      />
    </Card>
  )
}

function remainingText(status: AssistantStatus): string {
  const { hourly_remaining: hour, daily_remaining: day } = status.limits
  if (day === 0) return 'No questions left today.'
  if (hour === 0) return 'No questions left this hour.'
  return `${hour} question${hour === 1 ? '' : 's'} left this hour, ${day} today.`
}

export default function AssistantPage() {
  const queryClient = useQueryClient()
  const toast = useToast()
  const inputId = useId()
  const [text, setText] = useState('')
  const [pending, setPending] = useState<string | null>(null)
  const [clearing, setClearing] = useState(false)
  // Foods and context of replies in this visit; the history API keeps only the text.
  const [extras, setExtras] = useState<Record<number, Pick<AssistantReply, 'foods' | 'used'>>>({})
  const endRef = useRef<HTMLDivElement>(null)

  const status = useQuery({
    queryKey: STATUS_KEY,
    queryFn: ({ signal }) => getAssistantStatus(signal),
  })
  const configured = status.data?.configured === true
  const history = useQuery({
    queryKey: HISTORY_KEY,
    queryFn: ({ signal }) => getAssistantHistory(signal),
    enabled: configured,
  })

  const ask = useMutation({
    mutationFn: (question: string) => askAssistant(question, todayLocal()),
    onMutate: (question) => setPending(question),
    onSuccess: (answer) => {
      queryClient.setQueryData<AssistantMessage[]>(HISTORY_KEY, (current = []) => [
        ...current,
        answer.message,
        answer.reply,
      ])
      queryClient.setQueryData<AssistantStatus>(STATUS_KEY, (current) =>
        current ? { ...current, limits: answer.limits } : current,
      )
      setExtras((current) => ({
        ...current,
        [answer.reply.id]: { foods: answer.foods, used: answer.used },
      }))
      setText('')
    },
    // A refused question (a limit, say) may change what is left.
    onError: () => queryClient.invalidateQueries({ queryKey: STATUS_KEY }),
    onSettled: () => setPending(null),
  })
  const clear = useMutation({
    mutationFn: clearAssistantHistory,
    onSuccess: () => {
      queryClient.setQueryData<AssistantMessage[]>(HISTORY_KEY, [])
      setExtras({})
      setClearing(false)
      toast.success('Conversation deleted')
    },
  })

  const messages = history.data ?? []
  useEffect(() => {
    endRef.current?.scrollIntoView?.({ block: 'end', behavior: 'smooth' })
  }, [messages.length, pending])

  const max = status.data?.max_message_chars ?? 2000
  const tooLong = text.trim().length > max
  const outOfQuestions =
    status.data !== undefined &&
    (status.data.limits.hourly_remaining === 0 || status.data.limits.daily_remaining === 0)

  function send(question: string) {
    const value = question.trim()
    if (!value || value.length > max || ask.isPending) return
    ask.mutate(value)
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    send(text)
  }

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    // Enter sends; Shift+Enter starts a new line.
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault()
      send(text)
    }
  }

  return (
    <>
      <PageHeader
        title="AI Fitness Assistant"
        description="Ask about food, training and your goals. Answers use your profile, targets, diary and plans, and foods from FitPlanner's database."
        actions={
          configured && messages.length > 0 ? (
            <Button variant="outline" icon={Trash2} onClick={() => setClearing(true)}>
              Delete conversation
            </Button>
          ) : undefined
        }
      />

      {status.isPending && <Skeleton className="h-80 w-full" />}
      {status.isError && <Alert tone="danger">{status.error.message}</Alert>}
      {status.data && !configured && <NotSetUp />}

      {status.data && configured && (
        <Card className="flex flex-col">
          <CardContent className="flex-1 space-y-6">
            {history.isPending && <Skeleton className="h-40 w-full" />}
            {history.isError && <Alert tone="danger">{history.error.message}</Alert>}
            {history.data && messages.length === 0 && !pending && (
              <div className="text-center">
                <span className="mx-auto grid size-12 place-items-center rounded-2xl bg-brand-50 text-brand-700 dark:bg-brand-950 dark:text-brand-300">
                  <Bot className="size-6" aria-hidden />
                </span>
                <h2 className="mt-4 text-base font-semibold">What would you like to know?</h2>
                <p className="mt-1 text-sm text-muted">Try one of these, or ask your own.</p>
                <ul
                  className="mt-5 flex flex-wrap justify-center gap-2"
                  aria-label="Suggested questions"
                >
                  {SUGGESTIONS.map((suggestion) => (
                    <li key={suggestion}>
                      <button
                        type="button"
                        disabled={ask.isPending || outOfQuestions}
                        onClick={() => send(suggestion)}
                        className="inline-flex items-center gap-1.5 rounded-full border border-border px-3 py-1.5 text-sm text-muted transition-colors hover:bg-surface-muted hover:text-foreground disabled:opacity-60"
                      >
                        <Sparkles className="size-3.5" aria-hidden />
                        {suggestion}
                      </button>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {(messages.length > 0 || pending) && (
              <ol className="space-y-4" aria-label="Conversation" aria-live="polite">
                {messages.map((message) => (
                  <ChatMessageView
                    key={message.id}
                    message={message}
                    foods={extras[message.id]?.foods}
                    used={extras[message.id]?.used}
                  />
                ))}
                {pending && (
                  <>
                    <ChatMessageView
                      message={{ id: -1, role: 'user', content: pending, created_at: '' }}
                    />
                    <li className="flex items-center gap-2 pl-11 text-sm text-muted" role="status">
                      <LoaderCircle className="size-4 animate-spin" aria-hidden />
                      Thinking…
                    </li>
                  </>
                )}
              </ol>
            )}
            <div ref={endRef} />
          </CardContent>

          <form
            onSubmit={submit}
            className="space-y-2 border-t border-border p-4 sm:p-6"
            aria-label="Ask the assistant"
          >
            {ask.isError && <Alert tone="danger">{ask.error.message}</Alert>}
            <label htmlFor={inputId} className="sr-only">
              Your question
            </label>
            <div className="flex items-end gap-2">
              <textarea
                id={inputId}
                rows={2}
                value={text}
                placeholder="Ask about food, training or your goals"
                onChange={(event) => setText(event.target.value)}
                onKeyDown={onKeyDown}
                aria-invalid={tooLong || undefined}
                aria-describedby={`${inputId}-hint`}
                className={cn(controlClasses, 'min-h-11 flex-1 resize-y py-2.5')}
              />
              <Button
                type="submit"
                icon={Send}
                loading={ask.isPending}
                disabled={!text.trim() || tooLong || outOfQuestions}
              >
                Send
              </Button>
            </div>
            <p
              id={`${inputId}-hint`}
              className="flex flex-wrap justify-between gap-x-4 gap-y-1 text-xs text-muted"
            >
              <span>{remainingText(status.data)}</span>
              <span className={cn('tabular-nums', tooLong && 'text-red-600 dark:text-red-400')}>
                {formatNumber(text.trim().length, 0)} / {formatNumber(max, 0)}
              </span>
            </p>
            <p className="text-xs text-muted">{status.data.disclaimer}</p>
          </form>
        </Card>
      )}

      <Modal
        open={clearing}
        onClose={() => setClearing(false)}
        title="Delete the conversation?"
        description="Every message is removed. Questions asked today still count towards today's limit."
        size="sm"
        footer={
          <>
            <Button variant="ghost" onClick={() => setClearing(false)}>
              Cancel
            </Button>
            <Button variant="danger" loading={clear.isPending} onClick={() => clear.mutate()}>
              Delete
            </Button>
          </>
        }
      >
        {clear.isError && <Alert tone="danger">{clear.error.message}</Alert>}
      </Modal>
    </>
  )
}
