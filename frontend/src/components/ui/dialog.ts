import { useEffect, useRef, type MouseEvent, type SyntheticEvent } from 'react'

/**
 * Keeps a native <dialog> in step with React state. showModal() gives focus trapping,
 * Escape handling, a backdrop and an inert page behind the dialog without extra code,
 * and browsers return focus to the opening element when it closes.
 */
export function useNativeDialog(open: boolean, onClose: () => void) {
  const ref = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const dialog = ref.current
    if (!dialog) return
    if (open && !dialog.open) dialog.showModal()
    if (!open && dialog.open) dialog.close()
  }, [open])

  return {
    ref,
    // Escape: keep React as the source of truth instead of letting the browser close it.
    onCancel: (event: SyntheticEvent<HTMLDialogElement>) => {
      event.preventDefault()
      onClose()
    },
    // Closed by something else (for example a <form method="dialog">) while still open.
    onClose: () => {
      if (open) onClose()
    },
    // A click whose target is the <dialog> itself landed on the backdrop.
    onClick: (event: MouseEvent<HTMLDialogElement>) => {
      if (event.target === event.currentTarget) onClose()
    },
  }
}
