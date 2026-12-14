import '@testing-library/jest-dom/vitest';
import '@/lib/i18n';

import { cleanup } from '@testing-library/react';
import { afterEach, vi } from 'vitest';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});
