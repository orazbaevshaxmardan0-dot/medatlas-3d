import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router';

import { type Locale } from '@/lib/i18n';

import {
  forgotPassword,
  login,
  register,
  resetPassword,
  safeNext,
  tokenFromHash,
  verifyEmail,
} from './api';
import { AuthCard, Field, FormError, Submit } from './components/AuthForm';
import { preventing, useErrorMessage } from './form';

export function LoginPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const toMessage = useErrorMessage();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = preventing(async () => {
    setBusy(true);
    setError(null);
    try {
      await login(email, password);
      void navigate(safeNext(params.get('next')), { replace: true });
    } catch (err) {
      setError(toMessage(err));
    } finally {
      setBusy(false);
    }
  });

  return (
    <AuthCard title={t('auth.login.title')}>
      <form onSubmit={submit} noValidate={false}>
        <FormError message={error} />
        <Field
          label={t('auth.email')}
          name="email"
          type="email"
          autoComplete="email"
          value={email}
          onChange={setEmail}
          maxLength={254}
        />
        <Field
          label={t('auth.password')}
          name="password"
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={setPassword}
          maxLength={128}
        />
        <Submit busy={busy}>{t('auth.login.submit')}</Submit>
      </form>
      <div className="mt-4 flex justify-between text-sm">
        <Link to="/forgot-password" className="text-accent underline">
          {t('auth.login.forgot')}
        </Link>
        <Link to="/register" className="text-accent underline">
          {t('auth.login.toRegister')}
        </Link>
      </div>
    </AuthCard>
  );
}

export function RegisterPage() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const toMessage = useErrorMessage();
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [terms, setTerms] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = preventing(async () => {
    if (!terms) {
      setError(t('auth.register.termsRequired'));
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await register({
        full_name: fullName,
        email,
        password,
        locale: (i18n.language === 'en' ? 'en' : 'uz') satisfies Locale,
        accepted_terms: true,
      });
      void navigate('/explorer', { replace: true });
    } catch (err) {
      setError(toMessage(err));
    } finally {
      setBusy(false);
    }
  });

  return (
    <AuthCard title={t('auth.register.title')}>
      <form onSubmit={submit}>
        <FormError message={error} />
        <Field
          label={t('auth.fullName')}
          name="full_name"
          autoComplete="name"
          value={fullName}
          onChange={setFullName}
          minLength={2}
          maxLength={120}
        />
        <Field
          label={t('auth.email')}
          name="email"
          type="email"
          autoComplete="email"
          value={email}
          onChange={setEmail}
          maxLength={254}
        />
        <Field
          label={t('auth.password')}
          name="password"
          type="password"
          autoComplete="new-password"
          value={password}
          onChange={setPassword}
          minLength={10}
          maxLength={128}
          hint={t('auth.passwordHint')}
        />
        <label className="mb-5 flex items-start gap-2 text-sm">
          <input
            type="checkbox"
            checked={terms}
            onChange={(e) => setTerms(e.target.checked)}
            className="mt-1"
          />
          <span>{t('auth.register.terms')}</span>
        </label>
        <Submit busy={busy}>{t('auth.register.submit')}</Submit>
      </form>
      <p className="mt-4 text-sm">
        <Link to="/login" className="text-accent underline">
          {t('auth.register.toLogin')}
        </Link>
      </p>
    </AuthCard>
  );
}

export function VerifyEmailPage() {
  const { t } = useTranslation();
  const { hash } = useLocation();
  const [token] = useState(() => tokenFromHash(hash));
  const [state, setState] = useState<'pending' | 'ok' | 'error'>(token ? 'pending' : 'error');
  const started = useRef(false);

  useEffect(() => {
    // Tokens are single-use: StrictMode must not send the request twice.
    if (!token || started.current) return;
    started.current = true;
    verifyEmail(token).then(
      () => setState('ok'),
      () => setState('error'),
    );
  }, [token]);

  return (
    <AuthCard title={t('auth.verify.title')}>
      <p role="status">
        {state === 'pending'
          ? t('auth.verify.pending')
          : state === 'ok'
            ? t('auth.verify.ok')
            : t('auth.errors.TOKEN_INVALID')}
      </p>
    </AuthCard>
  );
}

export function ForgotPasswordPage() {
  const { t } = useTranslation();
  const toMessage = useErrorMessage();
  const [email, setEmail] = useState('');
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = preventing(async () => {
    setBusy(true);
    setError(null);
    try {
      await forgotPassword(email);
      setSent(true);
    } catch (err) {
      setError(toMessage(err));
    } finally {
      setBusy(false);
    }
  });

  return (
    <AuthCard title={t('auth.forgot.title')}>
      {sent ? (
        <p role="status">{t('auth.forgot.sent')}</p>
      ) : (
        <form onSubmit={submit}>
          <FormError message={error} />
          <Field
            label={t('auth.email')}
            name="email"
            type="email"
            autoComplete="email"
            value={email}
            onChange={setEmail}
            maxLength={254}
          />
          <Submit busy={busy}>{t('auth.forgot.submit')}</Submit>
        </form>
      )}
    </AuthCard>
  );
}

export function ResetPasswordPage() {
  const { t } = useTranslation();
  const { hash } = useLocation();
  const toMessage = useErrorMessage();
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const token = tokenFromHash(hash);

  const submit = preventing(async () => {
    if (!token) return;
    setBusy(true);
    setError(null);
    try {
      await resetPassword(token, password);
      setDone(true);
    } catch (err) {
      setError(toMessage(err));
    } finally {
      setBusy(false);
    }
  });

  return (
    <AuthCard title={t('auth.reset.title')}>
      {!token ? (
        <p role="alert">{t('auth.errors.TOKEN_INVALID')}</p>
      ) : done ? (
        <p role="status">
          {t('auth.reset.done')}{' '}
          <Link to="/login" className="text-accent underline">
            {t('auth.login.submit')}
          </Link>
        </p>
      ) : (
        <form onSubmit={submit}>
          <FormError message={error} />
          <Field
            label={t('auth.newPassword')}
            name="password"
            type="password"
            autoComplete="new-password"
            value={password}
            onChange={setPassword}
            minLength={10}
            maxLength={128}
            hint={t('auth.passwordHint')}
          />
          <Submit busy={busy}>{t('auth.reset.submit')}</Submit>
        </form>
      )}
    </AuthCard>
  );
}
