import { lazy, type ReactNode, Suspense } from 'react';

// Route-level code splitting: signed-in pages are not in the landing/explorer bundle.
const DashboardPage = lazy(() =>
  import('@/features/dashboard/DashboardPage').then((m) => ({ default: m.DashboardPage })),
);
const QuizListPage = lazy(() =>
  import('@/features/quiz/QuizListPage').then((m) => ({ default: m.QuizListPage })),
);
const QuizAttemptPage = lazy(() =>
  import('@/features/quiz/QuizAttemptPage').then((m) => ({ default: m.QuizAttemptPage })),
);
const QuizResultPage = lazy(() =>
  import('@/features/quiz/QuizResultPage').then((m) => ({ default: m.QuizResultPage })),
);
const SettingsPage = lazy(() =>
  import('@/features/account/SettingsPage').then((m) => ({ default: m.SettingsPage })),
);

function Lazy({ children }: { children: ReactNode }) {
  return <Suspense fallback={null}>{children}</Suspense>;
}

export function LazyDashboard() {
  return (
    <Lazy>
      <DashboardPage />
    </Lazy>
  );
}
export function LazyQuizList() {
  return (
    <Lazy>
      <QuizListPage />
    </Lazy>
  );
}
export function LazyQuizAttempt() {
  return (
    <Lazy>
      <QuizAttemptPage />
    </Lazy>
  );
}
export function LazyQuizResult() {
  return (
    <Lazy>
      <QuizResultPage />
    </Lazy>
  );
}
export function LazySettings() {
  return (
    <Lazy>
      <SettingsPage />
    </Lazy>
  );
}
