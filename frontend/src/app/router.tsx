import { createBrowserRouter, type RouteObject } from 'react-router';

import {
  LazyDashboard,
  LazyQuizAttempt,
  LazyQuizList,
  LazyQuizResult,
  LazySettings,
} from '@/app/lazyPages';
import { RequireAuth } from '@/app/RequireAuth';
import { RootLayout } from '@/app/RootLayout';
import { LazyAdminPage } from '@/features/admin/LazyAdminPage';
import {
  ForgotPasswordPage,
  LoginPage,
  RegisterPage,
  ResetPasswordPage,
  VerifyEmailPage,
} from '@/features/auth/pages';
import { ExplorerPage } from '@/features/explorer/ExplorerPage';
import { LandingPage } from '@/pages/LandingPage';
import { NotFoundPage } from '@/pages/NotFoundPage';
import { SystemStatusPage } from '@/pages/SystemStatusPage';

const guarded = (element: React.ReactNode) => <RequireAuth>{element}</RequireAuth>;

export const routes: RouteObject[] = [
  {
    element: <RootLayout />,
    children: [
      { path: '/', element: <LandingPage /> },
      { path: '/explorer', element: <ExplorerPage /> },
      { path: '/status', element: <SystemStatusPage /> },
      { path: '/login', element: <LoginPage /> },
      { path: '/register', element: <RegisterPage /> },
      { path: '/verify-email', element: <VerifyEmailPage /> },
      { path: '/forgot-password', element: <ForgotPasswordPage /> },
      { path: '/reset-password', element: <ResetPasswordPage /> },
      { path: '/app', element: guarded(<LazyDashboard />) },
      { path: '/app/quiz', element: guarded(<LazyQuizList />) },
      { path: '/app/quiz/:attemptId', element: guarded(<LazyQuizAttempt />) },
      { path: '/app/quiz/:attemptId/result', element: guarded(<LazyQuizResult />) },
      { path: '/app/settings', element: guarded(<LazySettings />) },
      {
        path: '/admin/*',
        element: (
          <RequireAuth roles={['content_reviewer', 'admin']}>
            <LazyAdminPage />
          </RequireAuth>
        ),
      },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
];

export const router = createBrowserRouter(routes);
