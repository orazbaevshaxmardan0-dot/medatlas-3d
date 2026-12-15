import type { Structure } from './types';

export type LayerKey = 'skeletal' | 'muscular' | 'landmark';
export type Layers = Record<LayerKey, string[]>;

/** Structure codes per layer (system); unknown systems count as skeletal. */
export function layersOf(structures: readonly Structure[]): Layers {
  const out: Layers = { skeletal: [], muscular: [], landmark: [] };
  for (const s of structures) {
    const key: LayerKey =
      s.system === 'muscular' || s.system === 'landmark' ? s.system : 'skeletal';
    out[key].push(s.code);
  }
  return out;
}
