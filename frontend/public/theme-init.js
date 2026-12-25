// Runs before React to avoid a flash of the wrong theme. Keep in sync with ThemeProvider.
;(function () {
  try {
    var saved = localStorage.getItem('fitplanner.theme')
    var prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches
    var dark = saved === 'dark' || ((saved === null || saved === 'system') && prefersDark)
    document.documentElement.classList.toggle('dark', dark)
  } catch (e) {
    // localStorage unavailable (private mode); fall back to the light theme.
  }
})()
