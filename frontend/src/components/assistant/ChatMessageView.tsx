import { Bot, Database, TriangleAlert, UserRound } from 'lucide-react'
import { Fragment } from 'react'

import { cn } from '@/lib/cn'
import { toBlocks, type Inline } from '@/lib/assistant'
import { formatNumber, formatRupees } from '@/lib/format'
import type { AssistantMessage, MentionedFood } from '@/types/api'

function Text({ parts }: { parts: Inline[] }) {
  return (
    <>
      {parts.map((part, index) =>
        part.bold ? (
          <strong key={index} className="font-semibold">
            {part.text}
          </strong>
        ) : (
          <Fragment key={index}>{part.text}</Fragment>
        ),
      )}
    </>
  )
}

/** A reply as paragraphs and lists: text only, never HTML. */
export function MessageText({ content }: { content: string }) {
  return (
    <div className="space-y-2">
      {toBlocks(content).map((block, index) => {
        if (block.kind === 'paragraph') {
          return (
            <p key={index}>
              {block.lines.map((line, i) => (
                <Fragment key={i}>
                  {i > 0 && <br />}
                  <Text parts={line} />
                </Fragment>
              ))}
            </p>
          )
        }
        const List = block.ordered ? 'ol' : 'ul'
        return (
          <List
            key={index}
            className={cn('space-y-1 pl-5', block.ordered ? 'list-decimal' : 'list-disc')}
          >
            {block.items.map((item, i) => (
              <li key={i}>
                <Text parts={item} />
              </li>
            ))}
          </List>
        )
      })}
    </div>
  )
}

/** The database's values for foods a reply names, so the numbers can be checked. */
function FoodFacts({ foods }: { foods: MentionedFood[] }) {
  return (
    <div className="mt-3 rounded-xl border border-border bg-surface p-3">
      <p className="flex items-center gap-1.5 text-xs font-medium text-muted">
        <Database className="size-3.5" aria-hidden />
        From FitPlanner’s food database
      </p>
      <ul className="mt-2 space-y-1.5 text-xs" aria-label="Foods from the database">
        {foods.map((food) => (
          <li key={food.id}>
            <span className="font-medium">{food.name}</span>
            <span className="text-muted tabular-nums">
              {' '}
              · {food.serving}: {formatNumber(food.per_serving.kcal, 0)} kcal, protein{' '}
              {formatNumber(food.per_serving.protein_g)} g
              {food.cost_per_serving_inr !== null &&
                `, about ${formatRupees(food.cost_per_serving_inr)}`}
            </span>
            {food.fits_you === false && (
              <span className="ml-1 inline-flex items-center gap-1 text-amber-700 dark:text-amber-300">
                <TriangleAlert className="size-3" aria-hidden />
                not for your diet or allergies
              </span>
            )}
          </li>
        ))}
      </ul>
    </div>
  )
}

interface ChatMessageViewProps {
  message: AssistantMessage
  foods?: MentionedFood[]
  used?: string[]
}

export function ChatMessageView({ message, foods = [], used = [] }: ChatMessageViewProps) {
  const mine = message.role === 'user'
  const Icon = mine ? UserRound : Bot
  return (
    <li className={cn('flex gap-3', mine && 'flex-row-reverse')}>
      <span
        className={cn(
          'grid size-8 shrink-0 place-items-center rounded-full',
          mine
            ? 'bg-brand-700 text-white dark:bg-brand-500 dark:text-brand-950'
            : 'bg-surface-muted text-muted',
        )}
        aria-hidden
      >
        <Icon className="size-4" />
      </span>
      <div
        className={cn(
          'max-w-[85%] min-w-0 rounded-2xl px-4 py-3 text-sm leading-relaxed',
          mine
            ? 'rounded-tr-sm bg-brand-50 text-foreground dark:bg-brand-950'
            : 'rounded-tl-sm bg-surface-muted',
        )}
      >
        <span className="sr-only">{mine ? 'You:' : 'Assistant:'}</span>
        {mine ? (
          <p className="whitespace-pre-wrap">{message.content}</p>
        ) : (
          <MessageText content={message.content} />
        )}
        {foods.length > 0 && <FoodFacts foods={foods} />}
        {used.length > 0 && (
          <p className="mt-2 text-xs text-muted">Answered using {used.join(', ')}.</p>
        )}
      </div>
    </li>
  )
}
