import { useEffect } from 'react'

const APP_NAME = 'FitPlanner'

/** Sets the browser tab title, e.g. "Diet Planner · FitPlanner". */
export function useDocumentTitle(title?: string): void {
  useEffect(() => {
    document.title = title ? `${title} · ${APP_NAME}` : APP_NAME
  }, [title])
}
