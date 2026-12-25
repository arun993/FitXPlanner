import { cn } from '@/lib/cn'

/** Placeholder block shown while content loads. Mark the loading region with aria-busy. */
export function Skeleton({ className }: { className?: string }) {
  return <div aria-hidden className={cn('animate-pulse rounded-md bg-surface-muted', className)} />
}
