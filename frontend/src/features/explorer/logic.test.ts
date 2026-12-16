import { Object3D } from 'three';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { demoApiModel, demoApiStructures } from '@/test/apiMock';

import {
  DEFAULT_MODEL,
  isDefaultModel,
  modelCode,
  modelFileUrl,
  SIGNED_IN_MODEL,
  sceneUrls,
  toManifest,
} from './manifest';
import { layersOf, vesselKind } from './layers';
import { meshKeysForCode, reconcileMeshes } from './mapping';
import { structureName } from './names';
import { materialFor } from './scene/materials';
import { meshKeyOf } from './scene/meshKey';
import { groupStructures, normalizeSearch, searchStructures } from './search';
import { isVisible, useExplorerStore } from './store';

const manifest = toManifest(demoApiModel, demoApiStructures);

describe('search (SRS SR-03)', () => {
  it('treats every apostrophe variant, case and diacritics as equal', () => {
    for (const v of ["O'mrov", 'Oʻmrov', 'O’mrov', 'Oʼmrov', 'omrov', 'OMROV']) {
      expect(normalizeSearch(v)).toBe('omrov');
    }
    expect(normalizeSearch('Os  scaphoïdeum')).toBe('os scaphoideum');
  });

  it('finds by Uzbek, English or Latin name; all tokens must match', () => {
    const names = (q: string) => searchStructures(manifest.structures, q).map((s) => s.code);
    expect(names("o'mrov")).toEqual(['bone.clavicle']);
    expect(names('clavicle')).toEqual(['bone.clavicle']);
    expect(names('Clavicula')).toEqual(['bone.clavicle']);
    expect(names('metacarpi III')).toContain('bone.metacarpal_3');
    expect(names('thumb distal')).toEqual(['bone.hand_phalanx_1_distal']);
    expect(names('zzzz')).toEqual([]);
    expect(names('  ')).toHaveLength(32);
  });

  it('groups structures in sort order', () => {
    const groups = groupStructures(manifest.structures).map(([g]) => g);
    expect(groups).toEqual([
      'shoulder_girdle',
      'arm',
      'forearm',
      'carpus',
      'metacarpus',
      'hand_phalanges',
    ]);
  });
});

describe('manifest', () => {
  it('accepts the demo manifest, which is flagged as demo with 32 mapped meshes', () => {
    expect(manifest.is_demo).toBe(true);
    expect(Object.keys(manifest.mesh_map)).toHaveLength(32);
    expect(manifest.structures).toHaveLength(32);
  });

  it('uz names use ʻ, never an ASCII apostrophe', () => {
    for (const s of manifest.structures) expect(s.names.uz).not.toMatch(/'/);
    const [clavicle] = manifest.structures;
    if (!clavicle) throw new Error('empty manifest');
    expect(structureName(clavicle, 'uz')).toBe('Oʻmrov suyagi');
    expect(structureName(clavicle, 'en')).toBe('Clavicle');
  });

  it('adapts the API: sides, LODs, and Latin fallback for hidden translations', () => {
    expect(manifest.mesh_map['bone.humerus.r']).toEqual({ code: 'bone.humerus', side: 'r' });
    expect(manifest.files.map((f) => f.lod)).toEqual([0, 1]);
    const [first] = demoApiStructures;
    if (!first) throw new Error('no structures');
    const hidden = toManifest(demoApiModel, [
      { ...first, names: { latin: 'Clavicula', uz: null, en: null } },
    ]);
    expect(hidden.structures[0]?.names).toEqual({ uz: 'Clavicula', en: 'Clavicula' });
    expect(() => toManifest({ ...demoApiModel, lods: [] }, [])).toThrow(/no LOD/);
  });

  it('resolves the LOD file URL against the page origin', () => {
    expect(modelFileUrl(manifest)).toBe('/models/demo_upper_limb/v1/lod0.glb');
    expect(modelFileUrl(manifest, 1)).toBe('/models/demo_upper_limb/v1/lod1.glb');
  });
});

describe('mesh mapping (SRS 3D-02)', () => {
  it('splits scene meshes into selectable, unmapped and missing', () => {
    const r = reconcileMeshes(['bone.humerus.r', 'stray'], {
      'bone.humerus.r': { code: 'bone.humerus', side: 'r' },
      'bone.ulna.r': { code: 'bone.ulna', side: 'r' },
    });
    expect([...r.selectable.keys()]).toEqual(['bone.humerus.r']);
    expect(r.unmapped).toEqual(['stray']);
    expect(r.missing).toEqual(['bone.ulna.r']);
  });

  it('finds mesh keys for a structure code', () => {
    expect(meshKeysForCode(manifest.mesh_map, 'bone.ulna')).toEqual(['bone.ulna.r']);
  });

  it('meshKeyOf prefers the original glTF name kept by GLTFLoader', () => {
    const o = new Object3D();
    o.name = 'bonehumerusr';
    o.userData['name'] = 'bone.humerus.r';
    expect(meshKeyOf(o)).toBe('bone.humerus.r');
    expect(meshKeyOf(new Object3D())).toBe('');
  });
});

describe('explorer store', () => {
  beforeEach(() => useExplorerStore.getState().reset());
  const s = () => useExplorerStore.getState();

  it('hiding the selected structure clears the selection; selecting a hidden one shows it', () => {
    s().select('bone.ulna');
    s().toggleHidden('bone.ulna');
    expect(s().selected).toBeNull();
    expect(isVisible(s(), 'bone.ulna')).toBe(false);
    s().select('bone.ulna');
    expect(isVisible(s(), 'bone.ulna')).toBe(true);
  });

  it('isolation shows only one structure and restores the previous hidden set (SRS 3D-07)', () => {
    s().toggleHidden('bone.radius');
    s().isolate('bone.humerus');
    expect(isVisible(s(), 'bone.humerus')).toBe(true);
    expect(isVisible(s(), 'bone.ulna')).toBe(false);
    s().toggleHidden('bone.humerus'); // ignored while isolated
    s().isolate('bone.ulna'); // switching isolation keeps the original snapshot
    s().exitIsolation();
    expect(s().isolated).toBeNull();
    expect([...s().hidden]).toEqual(['bone.radius']);
  });

  it('showAll, xray, focus and reset', () => {
    s().toggleHidden('bone.radius');
    s().showAll();
    expect(s().hidden.size).toBe(0);
    s().toggleXray();
    expect(s().xray).toBe(true);
    const before = s().focusRequest;
    s().focus();
    expect(s().focusRequest).toBe(before + 1);
    s().select('bone.ulna');
    s().reset();
    expect(s().selected).toBeNull();
    expect(s().xray).toBe(false);
  });
});

describe('model selection', () => {
  it('accepts plain model codes and falls back to the demo model', () => {
    expect(modelCode('upper_limb')).toBe('upper_limb');
    expect(modelCode(null)).toBe(DEFAULT_MODEL);
    expect(modelCode('../../etc')).toBe(DEFAULT_MODEL);
    expect(modelCode('Upper-Limb')).toBe(DEFAULT_MODEL);
  });

  it('opens the full model for signed-in users when the URL names none', () => {
    expect(modelCode(null, true)).toBe(SIGNED_IN_MODEL);
    expect(modelCode('../x', true)).toBe(SIGNED_IN_MODEL);
    expect(modelCode('demo_upper_limb', true)).toBe('demo_upper_limb');
    expect(isDefaultModel(null)).toBe(true);
    expect(isDefaultModel('upper_limb')).toBe(false);
  });
});

describe('materialFor (scene visual state)', () => {
  const s = (o: Partial<Parameters<typeof materialFor>[0]>) =>
    materialFor({ isSelected: false, isHovered: false, xray: false, anySelected: false, ...o });

  it('X-ray works with nothing selected: every bone becomes see-through', () => {
    expect(s({ xray: true })).toBe('xray');
  });

  it('X-ray with a selection keeps the selected bone solid and fades the rest', () => {
    expect(s({ xray: true, anySelected: true, isSelected: true })).toBe('selected');
    expect(s({ xray: true, anySelected: true })).toBe('ghost');
  });

  it('hover is a colour change, also in X-ray; plain state is the bone colour', () => {
    expect(s({ isHovered: true })).toBe('hovered');
    expect(s({ isHovered: true, xray: true, anySelected: true })).toBe('hovered');
    expect(s({})).toBe('base');
  });

  it('muscles keep their own colour for plain, hover and selection; X-ray is shared', () => {
    expect(s({ isMuscle: true })).toBe('muscle');
    expect(s({ isMuscle: true, isHovered: true })).toBe('muscleHovered');
    expect(s({ isMuscle: true, isSelected: true })).toBe('muscleSelected');
    expect(s({ isMuscle: true, xray: true })).toBe('xray');
  });
});

describe('layers (ADR-062)', () => {
  beforeEach(() => useExplorerStore.getState().reset());
  const st = () => useExplorerStore.getState();

  it('hides and shows a whole system at once and drops a hidden selection', () => {
    st().select('muscle.deltoid');
    st().setLayerHidden(['muscle.deltoid', 'muscle.biceps_brachii'], true);
    expect([...st().hidden].sort()).toEqual(['muscle.biceps_brachii', 'muscle.deltoid']);
    expect(st().selected).toBeNull();
    st().setLayerHidden(['muscle.deltoid', 'muscle.biceps_brachii'], false);
    expect(st().hidden.size).toBe(0);
  });

  it('does nothing while a structure is isolated', () => {
    st().isolate('bone.humerus');
    st().setLayerHidden(['muscle.deltoid'], true);
    expect(st().hidden.size).toBe(0);
  });
});

describe('progressive LOD (ADR-065)', () => {
  const lod = (level: number, bytes: number) => ({
    level,
    url: `/models/big/1/lod${level}.glb`,
    size_bytes: bytes,
    triangles: 1,
    sha256: 'x',
  });
  const big = toManifest({ ...demoApiModel, lods: [lod(0, 11_000_000), lod(1, 6_000_000)] }, []);
  afterEach(() => vi.unstubAllGlobals());

  it('small models load LOD0 directly', () => {
    expect(sceneUrls(manifest)).toEqual({ modelUrl: expect.stringMatching(/lod0\.glb$/) });
  });

  it('large models show LOD1 first, then LOD0', () => {
    expect(sceneUrls(big)).toEqual({
      modelUrl: '/models/big/1/lod0.glb',
      previewUrl: '/models/big/1/lod1.glb',
    });
  });

  it('Save-Data keeps the light LOD only', () => {
    vi.stubGlobal('navigator', { ...navigator, connection: { saveData: true } });
    expect(sceneUrls(big)).toEqual({ modelUrl: '/models/big/1/lod1.glb' });
  });
});

describe('landmarks (ADR-067)', () => {
  it('layersOf puts structures in their system layer', () => {
    const s = (code: string, system?: string) =>
      ({
        ...(manifest.structures[0] as (typeof manifest.structures)[number]),
        code,
        ...(system && { system }),
      }) as (typeof manifest.structures)[number];
    expect(
      layersOf([
        s('bone.femur'),
        s('muscle.soleus', 'muscular'),
        s('organ.liver', 'visceral'),
        s('vein.femoral', 'vascular'),
        s('landmark.olecranon', 'landmark'),
      ]),
    ).toEqual({
      skeletal: ['bone.femur'],
      muscular: ['muscle.soleus'],
      visceral: ['organ.liver'],
      vascular: ['vein.femoral'],
      landmark: ['landmark.olecranon'],
    });
  });

  it('landmark markers keep their colour in X-ray', () => {
    const base = {
      isSelected: false,
      isHovered: false,
      xray: true,
      anySelected: true,
      isLandmark: true,
    };
    expect(materialFor(base)).toBe('landmark');
    expect(materialFor({ ...base, isSelected: true })).toBe('landmarkSelected');
    expect(materialFor({ ...base, isHovered: true })).toBe('landmarkHovered');
  });
});

describe('organs (ADR-068)', () => {
  it('organs have their own colour and fade like other tissue in X-ray', () => {
    const base = {
      isSelected: false,
      isHovered: false,
      xray: false,
      anySelected: false,
      isOrgan: true,
    };
    expect(materialFor(base)).toBe('organ');
    expect(materialFor({ ...base, isSelected: true })).toBe('organSelected');
    expect(materialFor({ ...base, isHovered: true })).toBe('organHovered');
    expect(materialFor({ ...base, xray: true })).toBe('xray');
    expect(materialFor({ ...base, xray: true, anySelected: true })).toBe('ghost');
  });
});

describe('blood vessels (ADR-069)', () => {
  it('arteries are red and veins blue, chosen by code', () => {
    expect(vesselKind('artery.femoral')).toBe('artery');
    expect(vesselKind('vein.femoral')).toBe('vein');
    const base = { isSelected: false, isHovered: false, xray: false, anySelected: false };
    expect(materialFor({ ...base, vessel: 'artery' })).toBe('artery');
    expect(materialFor({ ...base, vessel: 'vein', isSelected: true })).toBe('veinSelected');
    expect(materialFor({ ...base, vessel: 'vein', isHovered: true })).toBe('veinHovered');
    expect(materialFor({ ...base, vessel: 'artery', xray: true })).toBe('xray');
  });
});
