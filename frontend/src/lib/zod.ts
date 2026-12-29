import { z } from 'zod'

// Zod 4 compiles fast validators with `new Function`, which the Content-Security-Policy
// (script-src 'self', no 'unsafe-eval') blocks; even its check for that is reported as a
// violation. Validation works the same without it. Import z from here, not from 'zod'.
z.config({ jitless: true })

export { z }
