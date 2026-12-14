import { render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';

import { setLocale } from '@/lib/i18n';

import { SceneErrorBoundary } from './SceneErrorBoundary';

function Broken(): never {
  throw new Error('Could not load lod0.glb');
}

describe('SceneErrorBoundary', () => {
  it('keeps a failed 3D load inside the scene area', () => {
    setLocale('uz');
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => undefined);
    const error = vi.spyOn(console, 'error').mockImplementation(() => undefined);
    render(
      <div>
        <p>Roʻyxat</p>
        <SceneErrorBoundary>
          <Broken />
        </SceneErrorBoundary>
      </div>,
    );
    expect(screen.getByRole('alert')).toHaveTextContent('3D modelni yuklab boʻlmadi');
    expect(screen.getByRole('button', { name: 'Qayta yuklash' })).toBeInTheDocument();
    expect(screen.getByText('Roʻyxat')).toBeInTheDocument();
    expect(warn).toHaveBeenCalled();
    warn.mockRestore();
    error.mockRestore();
  });
});
