import { lazy, Suspense } from 'react';

// SRS FE-06: the admin area is a separate chunk, loaded only for reviewers and admins.
const AdminPage = lazy(() => import('./AdminPage'));

export function LazyAdminPage() {
  return (
    <Suspense fallback={null}>
      <AdminPage />
    </Suspense>
  );
}
