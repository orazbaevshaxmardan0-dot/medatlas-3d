/** Model manifest written by assets-pipeline (SRS AP-05); same shape as GET /models/{code} (SRS 3D-02). */

export type Side = 'l' | 'r' | 'm';
export type ReviewStatus = 'draft' | 'in_review' | 'approved' | 'changes_requested' | 'archived';

export interface Structure {
  /** Database id (API only; manifests written by assets-pipeline have none). */
  id?: string;
  code: string;
  /** "skeletal" | "muscular" (API, ADR-062); pipeline manifests omit it: bones. */
  system?: string;
  region: string;
  group: string;
  sort_order: number;
  latin_name: string;
  names: { en: string; uz: string };
  review_status: ReviewStatus;
}

export interface ModelFile {
  lod: number;
  url: string;
  bytes: number;
  sha256: string;
  triangles: number;
}

export interface MeshEntry {
  code: string;
  side: Side;
}

export interface ModelManifest {
  schema: 1;
  model_code: string;
  version: string;
  is_demo: boolean;
  license: { name: string; attribution: string; source?: string };
  files: ModelFile[];
  mesh_map: Record<string, MeshEntry>;
  structures: Structure[];
}
