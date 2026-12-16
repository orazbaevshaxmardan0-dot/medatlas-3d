import type { Structure } from './types';

export type LayerKey = 'skeletal' | 'muscular' | 'visceral' | 'landmark';
export type Layers = Record<LayerKey, string[]>;

/** Structure codes per layer (system); unknown systems count as skeletal. */
export function layersOf(structures: readonly Structure[]): Layers {
  const out: Layers = { skeletal: [], muscular: [], visceral: [], landmark: [] };
  for (const s of structures) {
    const key: LayerKey =
      s.system === 'muscular' || s.system === 'visceral' || s.system === 'landmark'
        ? s.system
        : 'skeletal';
    out[key].push(s.code);
  }
  return out;
}
