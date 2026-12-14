import path from 'node:path';
import { fileURLToPath } from 'node:url';

/** Where the E2E backend writes emails (EMAIL_PROVIDER=file). */
export const OUTBOX = path.join(path.dirname(fileURLToPath(import.meta.url)), '.outbox');
