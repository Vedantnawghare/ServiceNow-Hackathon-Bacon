import React, { useEffect, useRef, useState } from 'react';
import { Bell, Check } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../hooks/AuthContext';
import { useI18n } from '../i18n/I18nContext';
import { api } from '../services/api';
import type { NotificationItem } from '../types';

export function NotificationCenter() {
  const { user } = useAuth();
  const { lang, t } = useI18n();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [items, setItems] = useState<NotificationItem[]>([]);
  const containerRef = useRef<HTMLDivElement>(null);

  const load = async () => {
    if (!user) return;
    try {
      const data =
        user.role === 'student'
          ? await api.getStudentNotifications()
          : await api.getCounsellorNotifications();
      setItems(data);
    } catch {
      // ignore transient poll error
    }
  };

  useEffect(() => {
    load();
    const timer = setInterval(load, 25000);
    return () => clearInterval(timer);
  }, [user?.id, user?.role]);

  useEffect(() => {
    const onClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', onClickOutside);
    return () => document.removeEventListener('mousedown', onClickOutside);
  }, []);

  const unreadCount = items.filter((n) => !n.is_read).length;

  const handleOpenItem = async (item: NotificationItem) => {
    if (!item.is_read && user) {
      try {
        if (user.role === 'student') {
          await api.markStudentNotificationRead(item.id);
        } else {
          await api.markCounsellorNotificationRead(item.id);
        }
        setItems((prev) => prev.map((x) => (x.id === item.id ? { ...x, is_read: true } : x)));
      } catch {
        // ignore
      }
    }
    setOpen(false);
    if (item.link_path) {
      navigate(item.link_path);
    }
  };

  return (
    <div ref={containerRef} className="relative">
      <button
        type="button"
        onClick={() => {
          setOpen((v) => !v);
          if (!open) load();
        }}
        aria-label={t.common.notifications}
        className="relative inline-flex h-10 w-10 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
      >
        <Bell className="h-4 w-4" />
        {unreadCount > 0 && (
          <span className="absolute -right-1 -top-1 flex h-5 min-w-[20px] items-center justify-center rounded-full bg-teal-600 px-1 text-[11px] font-semibold text-white">
            {unreadCount}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 z-40 mt-2 w-80 sm:w-96 rounded-xl border border-slate-200 bg-white shadow-xl">
          <div className="flex items-center justify-between border-b border-slate-100 px-4 py-3">
            <span className="text-sm font-semibold text-slate-900">{t.common.notifications}</span>
            <span className="text-xs text-slate-500">{unreadCount} unread</span>
          </div>
          <div className="max-h-80 overflow-y-auto divide-y divide-slate-100">
            {items.length === 0 ? (
              <p className="px-4 py-6 text-center text-xs text-slate-500">{t.common.noNotifications}</p>
            ) : (
              items.map((n) => (
                <button
                  key={n.id}
                  type="button"
                  onClick={() => handleOpenItem(n)}
                  className={`w-full px-4 py-3 text-left transition-colors hover:bg-slate-50 ${
                    !n.is_read ? 'bg-teal-50/40' : ''
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <p className="text-sm font-medium text-slate-900">
                      {lang === 'hi' ? n.title_hi : n.title_en}
                    </p>
                    {!n.is_read ? (
                      <span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-teal-600" />
                    ) : (
                      <Check className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-300" />
                    )}
                  </div>
                  <p className="mt-1 text-xs text-slate-600 line-clamp-2">
                    {lang === 'hi' ? n.body_hi : n.body_en}
                  </p>
                </button>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
}
