import { Component, type ReactNode } from 'react';

import i18n from '@/lib/i18n';

interface Props {
  children: ReactNode;
}
interface State {
  failed: boolean;
}

/**
 * Keeps a failed 3D load (network, decoder, WebGL context) inside the scene area: the
 * structure list, info panel and quiz stay usable, and the user can reload to try again.
 */
export class SceneErrorBoundary extends Component<Props, State> {
  override state: State = { failed: false };

  static getDerivedStateFromError(): State {
    return { failed: true };
  }

  override componentDidCatch(error: unknown) {
    console.warn('3D scene failed', error);
  }

  override render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div
        role="alert"
        className="m-6 flex flex-col items-start gap-3 rounded-lg border border-warning/40 p-4 text-warning"
      >
        <p>{i18n.t('explorer.modelError')}</p>
        <button
          type="button"
          className="h-10 rounded-md border border-border bg-surface-raised px-3 text-sm font-semibold text-text"
          // the loader caches a failed file, so a clean retry is a page reload
          onClick={() => window.location.reload()}
        >
          {i18n.t('explorer.retry')}
        </button>
      </div>
    );
  }
}
