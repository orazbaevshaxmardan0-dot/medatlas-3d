import { act, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { setLocale } from '@/lib/i18n';
import { mockApi } from '@/test/apiMock';
import { renderRoute } from '@/test/render';

import { useExplorerStore } from './store';

/** Title of the structure info panel (the AI tutor panel below has its own h2). */
const infoHeading = () =>
  within(screen.getByRole('complementary')).getByRole('heading', { level: 2 });

// WebGL is not available in jsdom: replace the canvas with a stub that exposes the
// same contract (props in, store actions out) so the page can be tested end to end.
vi.mock('./scene/ExplorerScene', () => ({
  default: ({
    meshMap,
    ariaLabel,
  }: {
    meshMap: Record<string, { code: string }>;
    ariaLabel: string;
  }) => (
    <div role="img" aria-label={ariaLabel}>
      {Object.entries(meshMap).map(([key, e]) => (
        <button
          key={key}
          type="button"
          data-testid={`mesh-${key}`}
          onClick={() => useExplorerStore.getState().select(e.code)}
        >
          {key}
        </button>
      ))}
    </div>
  ),
}));

const webgl = vi.hoisted(() => ({ value: true }));
vi.mock('./webgl', () => ({ hasWebGL2: () => webgl.value }));

function mockManifest(status = 200) {
  mockApi({ modelStatus: status });
}

describe('ExplorerPage', () => {
  beforeEach(() => {
    webgl.value = true;
    setLocale('uz');
    act(() => useExplorerStore.getState().reset());
  });

  it('shows the demo warning, the grouped list and the scene', async () => {
    mockManifest();
    renderRoute('/explorer');
    expect(await screen.findByRole('note')).toHaveTextContent('DEMO model');
    expect(await screen.findByRole('img', { name: /3D modeli/ })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Yelka kamari' })).toBeInTheDocument();
    expect(
      screen.getByText('Manba: MedAtlas 3D schematic demo geometry — not anatomical data.'),
    ).toBeInTheDocument();
  });

  it('a signed-in user gets bones + muscles by default, then the skeleton, then the demo', async () => {
    const fetchSpy = mockApi({ signedIn: true });
    renderRoute('/explorer');
    expect(await screen.findByRole('note')).toHaveTextContent('DEMO model');
    const paths = fetchSpy.mock.calls
      .map(([input]) => new URL(String(input)).pathname)
      .filter((p) => p.startsWith('/api/v1/models/'));
    // Order of the fallback chain (another component may load the demo on its own first).
    expect(paths.slice(-3)).toEqual([
      '/api/v1/models/musculoskeletal',
      '/api/v1/models/skeleton',
      '/api/v1/models/demo_upper_limb',
    ]);
    // The demo has bones only: no layer buttons.
    expect(screen.queryByRole('group', { name: 'Qatlamlar' })).not.toBeInTheDocument();
  });

  it('picking a mesh fills the info panel with Latin, both names and the draft badge', async () => {
    mockManifest();
    renderRoute('/explorer');
    await userEvent.click(await screen.findByTestId('mesh-bone.humerus.r'));
    const panel = screen.getByRole('complementary', { name: 'Yelka suyagi' });
    expect(within(panel).getAllByText('Humerus')).toHaveLength(3); // title latin, dl latin, English name
    expect(within(panel).getByText('Qoralama — mutaxassis tekshirmagan')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Yelka suyagi', pressed: true })).toBeInTheDocument();
  });

  it('search matches any apostrophe variant and selects from the keyboard (SRS 3D-11)', async () => {
    mockManifest();
    renderRoute('/explorer');
    const input = await screen.findByPlaceholderText(/Suyak nomi/);
    await userEvent.type(input, 'no’xat');
    const list = screen.getByRole('navigation', { name: 'Tuzilmalar' });
    expect(within(list).getAllByRole('button', { name: /^No/ })).toHaveLength(1);
    within(list).getByRole('button', { name: /^No/ }).focus();
    await userEvent.keyboard('{Enter}');
    expect(infoHeading()).toHaveTextContent('Noʻxatsimon suyak');
  });

  it('isolate and keyboard shortcuts: I toggles isolation, Esc clears', async () => {
    mockManifest();
    renderRoute('/explorer');
    await userEvent.click(await screen.findByTestId('mesh-bone.ulna.r'));
    await userEvent.click(screen.getByRole('button', { name: 'Ajratib koʻrsatish' }));
    expect(useExplorerStore.getState().isolated).toBe('bone.ulna');
    expect(screen.getAllByRole('button', { name: 'Ajratishdan chiqish' }).length).toBeGreaterThan(
      0,
    );

    await userEvent.keyboard('i');
    expect(useExplorerStore.getState().isolated).toBeNull();
    await userEvent.keyboard('x');
    expect(useExplorerStore.getState().xray).toBe(true);
    await userEvent.keyboard('{Escape}');
    expect(useExplorerStore.getState().selected).toBeNull();
    expect(screen.getByText('Modeldan yoki roʻyxatdan suyakni tanlang')).toBeInTheDocument();
  });

  it('hide from the info panel strikes the item in the list; show all restores it', async () => {
    mockManifest();
    renderRoute('/explorer');
    await userEvent.click(await screen.findByTestId('mesh-bone.radius.r'));
    await userEvent.click(screen.getByRole('button', { name: 'Yashirish' }));
    expect(screen.getByRole('button', { name: 'Koʻrsatish: Bilak suyagi' })).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Hammasini koʻrsatish' }));
    expect(screen.getByRole('button', { name: 'Yashirish: Bilak suyagi' })).toBeInTheDocument();
  });

  it('typing a shortcut letter in the search box does not trigger it', async () => {
    mockManifest();
    renderRoute('/explorer');
    await userEvent.type(await screen.findByPlaceholderText(/Suyak nomi/), 'x');
    expect(useExplorerStore.getState().xray).toBe(false);
  });

  it('without WebGL2 shows a message but keeps the list and panel (SRS 3D-10)', async () => {
    webgl.value = false;
    mockManifest();
    renderRoute('/explorer');
    expect(await screen.findByRole('alert')).toHaveTextContent('WebGL2');
    expect(screen.queryByRole('img')).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Tirsak suyagi' }));
    expect(infoHeading()).toHaveTextContent('Tirsak suyagi');
  });

  it('reports a manifest load error', async () => {
    mockManifest(404);
    renderRoute('/explorer');
    expect(await screen.findByRole('alert')).toHaveTextContent('Modelni yuklab boʻlmadi');
  });

  it('English UI shows English names', async () => {
    setLocale('en');
    mockManifest();
    renderRoute('/explorer');
    await userEvent.click(await screen.findByTestId('mesh-bone.scaphoid.r'));
    expect(infoHeading()).toHaveTextContent('Scaphoid bone');
    setLocale('uz');
  });
});
