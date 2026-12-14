import { create } from 'zustand';

/**
 * Explorer view state. Keys are structure codes (e.g. "bone.humerus"), not mesh keys,
 * so the list, the info panel and the 3D scene share one vocabulary.
 */
export interface ExplorerState {
  selected: string | null;
  hovered: string | null;
  hidden: ReadonlySet<string>;
  /** Isolated structure; `hiddenBeforeIsolation` restores the prior state (SRS 3D-07). */
  isolated: string | null;
  hiddenBeforeIsolation: ReadonlySet<string> | null;
  xray: boolean;
  /** Incremented to ask the camera to fly to `selected` (or to the whole model when null). */
  focusRequest: number;

  select: (code: string | null) => void;
  hover: (code: string | null) => void;
  toggleHidden: (code: string) => void;
  isolate: (code: string) => void;
  exitIsolation: () => void;
  showAll: () => void;
  /** Show or hide a whole layer (e.g. every muscle) at once. */
  setLayerHidden: (codes: readonly string[], hide: boolean) => void;
  toggleXray: () => void;
  focus: () => void;
  reset: () => void;
}

const initial = {
  selected: null,
  hovered: null,
  hidden: new Set<string>(),
  isolated: null,
  hiddenBeforeIsolation: null,
  xray: false,
  focusRequest: 0,
} satisfies Partial<ExplorerState>;

export const useExplorerStore = create<ExplorerState>((set, get) => ({
  ...initial,

  select: (code) => {
    // Selecting a hidden structure makes it visible again.
    const { hidden } = get();
    if (code && hidden.has(code)) {
      const next = new Set(hidden);
      next.delete(code);
      set({ selected: code, hidden: next });
    } else {
      set({ selected: code });
    }
  },

  hover: (code) => {
    if (get().hovered !== code) set({ hovered: code });
  },

  toggleHidden: (code) => {
    const { hidden, selected, isolated } = get();
    if (isolated) return; // hiding is disabled while isolating
    const next = new Set(hidden);
    if (next.has(code)) next.delete(code);
    else next.add(code);
    set({ hidden: next, selected: selected === code && next.has(code) ? null : selected });
  },

  isolate: (code) => {
    const { isolated, hidden, hiddenBeforeIsolation } = get();
    set({
      isolated: code,
      selected: code,
      hiddenBeforeIsolation: isolated ? hiddenBeforeIsolation : hidden,
      focusRequest: get().focusRequest + 1,
    });
  },

  exitIsolation: () => {
    const { isolated, hiddenBeforeIsolation } = get();
    if (!isolated) return;
    set({
      isolated: null,
      hidden: hiddenBeforeIsolation ?? new Set(),
      hiddenBeforeIsolation: null,
    });
  },

  showAll: () => set({ hidden: new Set(), isolated: null, hiddenBeforeIsolation: null }),

  setLayerHidden: (codes, hide) => {
    const { hidden, selected, isolated } = get();
    if (isolated) return;
    const next = new Set(hidden);
    for (const c of codes) {
      if (hide) next.add(c);
      else next.delete(c);
    }
    set({ hidden: next, selected: selected && next.has(selected) ? null : selected });
  },

  toggleXray: () => set({ xray: !get().xray }),

  focus: () => set({ focusRequest: get().focusRequest + 1 }),

  reset: () => set({ ...initial, hidden: new Set(), focusRequest: get().focusRequest + 1 }),
}));

/** Is the structure drawn at all (hidden set + isolation)? */
export function isVisible(
  state: Pick<ExplorerState, 'hidden' | 'isolated'>,
  code: string,
): boolean {
  if (state.isolated) return state.isolated === code;
  return !state.hidden.has(code);
}
