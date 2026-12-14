import { useEffect } from 'react';

import { useExplorerStore } from './store';

/** Esc clear · F focus · I isolate · H hide · X x-ray. Ignored while typing in a field. */
export function useExplorerShortcuts(): void {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const target = e.target as HTMLElement | null;
      if (
        target &&
        (target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName))
      ) {
        return;
      }
      const s = useExplorerStore.getState();
      switch (e.key.toLowerCase()) {
        case 'escape':
          if (s.isolated) s.exitIsolation();
          else s.select(null);
          break;
        case 'f':
          s.focus();
          break;
        case 'i':
          if (s.selected) {
            if (s.isolated === s.selected) s.exitIsolation();
            else s.isolate(s.selected);
          }
          break;
        case 'h':
          if (s.selected) s.toggleHidden(s.selected);
          break;
        case 'x':
          s.toggleXray();
          break;
        default:
          return;
      }
      e.preventDefault();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);
}
