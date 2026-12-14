import { type ReactNode, useId } from 'react';

import { Button } from '@/components/ui/button';

export function AuthCard({ title, children }: { title: string; children: ReactNode }) {
  return (
    <main className="mx-auto max-w-md px-6 py-14">
      <h1 className="font-display text-3xl font-bold">{title}</h1>
      <div className="mt-6 rounded-lg border border-border bg-surface p-6">{children}</div>
    </main>
  );
}

interface FieldProps {
  label: string;
  name: string;
  type?: 'text' | 'email' | 'password';
  autoComplete: string;
  value: string;
  onChange: (value: string) => void;
  minLength?: number;
  maxLength?: number;
  hint?: string;
}

export function Field({ label, name, type = 'text', hint, onChange, ...rest }: FieldProps) {
  const id = useId();
  const hintId = `${id}-hint`;
  return (
    <div className="mb-4">
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium">
        {label}
      </label>
      <input
        id={id}
        name={name}
        type={type}
        required
        aria-describedby={hint ? hintId : undefined}
        onChange={(e) => onChange(e.target.value)}
        className="h-11 w-full rounded-md border border-border bg-bg px-3 text-text"
        {...rest}
      />
      {hint && (
        <p id={hintId} className="mt-1 text-xs text-text-muted">
          {hint}
        </p>
      )}
    </div>
  );
}

export function FormError({ message }: { message: string | null }) {
  if (!message) return null;
  return (
    <p
      role="alert"
      className="mb-4 rounded-md border border-danger/40 bg-danger/10 p-3 text-sm text-danger"
    >
      {message}
    </p>
  );
}

export function Submit({ busy, children }: { busy: boolean; children: ReactNode }) {
  return (
    <Button type="submit" disabled={busy} className="w-full">
      {children}
    </Button>
  );
}
