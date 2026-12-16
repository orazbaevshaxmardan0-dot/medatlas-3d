import type { Structure } from './types';

export type LayerKey = 'skeletal' | 'muscular' | 'visceral' | 'vascular' | 'landmark';
export type Layers = Record<LayerKey, string[]>;

/** Structure codes per layer (system); unknown systems count as skeletal. */
/** Vessels are coloured by kind; the code says which ("artery.*" or "vein.*", ADR-069). */
export function vesselKind(code: string): 'artery' | 'vein' {
  return code.startsWith('vein.') ? 'vein' : 'artery';
}

export function layersOf(structures: readonly Structure[]): Layers {
  const out: Layers = { skeletal: [], muscular: [], visceral: [], vascular: [], landmark: [] };
  for (const s of structures) {
    const key: LayerKey =
      s.system === 'muscular' ||
      s.system === 'visceral' ||
      s.system === 'vascular' ||
      s.system === 'landmark'
        ? s.system
        : 'skeletal';
    out[key].push(s.code);
  }
  return out;
}
