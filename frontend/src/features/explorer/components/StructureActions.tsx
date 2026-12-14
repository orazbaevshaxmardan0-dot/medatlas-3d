import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { Button } from '@/components/ui/button';
import { reportError } from '@/features/account/api';
import { useAuthStore } from '@/features/auth/store';
import { getBookmarks, setBookmark } from '@/features/dashboard/api';

/** Bookmark and "report an error" for the selected structure (PRD US-401, US-701). */
export function StructureActions({ structureId }: { structureId: string | undefined }) {
  const { t } = useTranslation();
  const client = useQueryClient();
  const loggedIn = useAuthStore((s) => s.status === 'authenticated');
  const [reporting, setReporting] = useState(false);
  const [comment, setComment] = useState('');
  const bookmarks = useQuery({
    queryKey: ['bookmarks'],
    queryFn: getBookmarks,
    enabled: loggedIn,
  });
  const marked = bookmarks.data?.some((b) => b.id === structureId) ?? false;
  const toggle = useMutation({
    mutationFn: () => setBookmark(structureId ?? '', !marked),
    onSuccess: () => void client.invalidateQueries({ queryKey: ['bookmarks'] }),
  });
  const report = useMutation({
    mutationFn: () => reportError('structure', structureId ?? '', comment),
    onSuccess: () => {
      setReporting(false);
      setComment('');
    },
  });

  if (!loggedIn || !structureId) return null;
  return (
    <div className="flex flex-col gap-2 border-t border-border px-5 py-3">
      <div className="flex flex-wrap gap-2">
        <Button
          variant="secondary"
          size="sm"
          aria-pressed={marked}
          disabled={toggle.isPending}
          onClick={() => toggle.mutate()}
        >
          {marked ? t('explorer.unbookmark') : t('explorer.bookmark')}
        </Button>
        <Button variant="ghost" size="sm" onClick={() => setReporting(!reporting)}>
          {t('explorer.reportError')}
        </Button>
      </div>
      {report.isSuccess && (
        <p role="status" className="text-sm text-success">
          {t('explorer.reportThanks')}
        </p>
      )}
      {reporting && (
        <form
          className="flex flex-col gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            if (comment.trim().length >= 5) report.mutate();
          }}
        >
          <label className="flex flex-col gap-1 text-sm">
            {t('explorer.reportLabel')}
            <textarea
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              maxLength={2000}
              rows={3}
              className="rounded-md border border-border bg-bg p-2"
            />
          </label>
          <Button size="sm" className="self-start" disabled={comment.trim().length < 5}>
            {t('explorer.reportSend')}
          </Button>
        </form>
      )}
    </div>
  );
}
