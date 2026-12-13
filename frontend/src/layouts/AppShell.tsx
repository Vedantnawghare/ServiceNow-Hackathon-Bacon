import React, { useState } from 'react';
import {
  Activity,
  BarChart3,
  BookOpen,
  CalendarClock,
  ClipboardList,
  Compass,
  HeartHandshake,
  Home,
  LogOut,
  Menu,
  MessageSquareHeart,
  Settings,
  ShieldCheck,
  X,
} from 'lucide-react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import { NotificationCenter } from '../components/NotificationCenter';
import { BeaconLogo } from '../components/ui/BeaconLogo';
import { LanguageSelector } from '../components/ui/LanguageSelector';
import { useAuth } from '../hooks/AuthContext';
import { useI18n } from '../i18n/I18nContext';
import { cn } from '../utils/cn';

export function AppShell() {
  const { user, logout } = useAuth();
  const { t } = useI18n();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const studentNav = [
    { to: '/student/dashboard', label: t.nav.dashboard, icon: Home },
    { to: '/student/my-pattern', label: t.nav.myPattern, icon: Activity },
    { to: '/student/mirror', label: t.nav.mirror, icon: MessageSquareHeart },
    { to: '/student/support', label: t.nav.requestSupport, icon: HeartHandshake },
    { to: '/student/cases', label: t.nav.myCases, icon: Compass },
    { to: '/student/resources', label: t.nav.resources, icon: BookOpen },
    { to: '/student/settings', label: t.nav.settings, icon: Settings },
  ];

  const counsellorNav = [
    { to: '/counsellor/dashboard', label: t.nav.adviserDashboard, icon: Home },
    { to: '/counsellor/cases', label: t.nav.caseQueue, icon: ClipboardList },
    { to: '/counsellor/followups', label: t.nav.followups, icon: CalendarClock },
    { to: '/counsellor/insights', label: t.nav.insights, icon: BarChart3 },
    { to: '/counsellor/settings', label: t.nav.settings, icon: Settings },
  ];

  const navItems = user?.role === 'counsellor' ? counsellorNav : studentNav;

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const renderLinks = (onNavigate?: () => void) => (
    <nav className="space-y-1 px-3 py-4" aria-label="Main navigation">
      {navItems.map((item) => {
        const Icon = item.icon;
        return (
          <NavLink
            key={item.to}
            to={item.to}
            onClick={onNavigate}
            className={({ isActive }) =>
              cn(
                'flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors min-h-[44px]',
                isActive
                  ? 'bg-[#0F2942] text-white shadow-sm'
                  : 'text-slate-700 hover:bg-slate-100 hover:text-slate-900'
              )
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            <span>{item.label}</span>
          </NavLink>
        );
      })}
      <div className="pt-4 mt-4 border-t border-slate-200 space-y-1">
        <Link
          to="/privacy"
          onClick={onNavigate}
          className="flex items-center gap-3 rounded-lg px-3 py-2 text-xs font-medium text-slate-600 hover:bg-slate-100"
        >
          <ShieldCheck className="h-4 w-4 shrink-0 text-teal-700" />
          <span>{t.common.privacyLink}</span>
        </Link>
      </div>
    </nav>
  );

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      {/* Subtle synthetic prototype banner */}
      <div className="bg-[#0F2942] px-4 py-1.5 text-center text-[11px] font-medium text-slate-200">
        {t.brand.syntheticBanner}
      </div>

      {/* Top Navigation Bar */}
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur-sm">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-3 px-4 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation menu"
              className="inline-flex h-10 w-10 items-center justify-center rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-50 lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
            <Link to={user?.role === 'counsellor' ? '/counsellor/dashboard' : '/student/dashboard'}>
              <BeaconLogo />
            </Link>
          </div>

          <div className="flex items-center gap-2.5 sm:gap-3">
            <LanguageSelector />
            <NotificationCenter />

            <div className="hidden sm:flex items-center gap-2.5 border-l border-slate-200 pl-3">
              <div className="text-right leading-tight">
                <p className="text-sm font-semibold text-slate-900">{user?.full_name}</p>
                <p className="text-[11px] text-slate-500">
                  {user?.institutional_id} • {user?.department_name || 'University'}
                </p>
              </div>
              <button
                type="button"
                onClick={handleLogout}
                title={t.common.logout}
                aria-label={t.common.logout}
                className="inline-flex h-10 items-center gap-1.5 rounded-lg border border-slate-200 px-3 text-xs font-medium text-slate-700 hover:bg-slate-50"
              >
                <LogOut className="h-3.5 w-3.5" />
                <span className="hidden md:inline">{t.common.logout}</span>
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content Shell */}
      <div className="mx-auto flex w-full max-w-7xl flex-1 gap-6 px-4 py-6 sm:px-6">
        {/* Desktop Sidebar */}
        <aside className="hidden w-64 shrink-0 lg:block">
          <div className="sticky top-24 rounded-xl border border-slate-200 bg-white shadow-sm">
            {renderLinks()}
          </div>
        </aside>

        {/* Main View */}
        <main className="min-w-0 flex-1">
          <Outlet />
        </main>
      </div>

      {/* Mobile Collapsible Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-900/40"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <div className="relative z-10 flex w-72 max-w-[85vw] flex-col bg-white shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3.5">
              <BeaconLogo />
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                aria-label="Close navigation menu"
                className="inline-flex h-9 w-9 items-center justify-center rounded-lg text-slate-600 hover:bg-slate-100"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <div className="flex-1 overflow-y-auto">{renderLinks(() => setMobileOpen(false))}</div>
            <div className="border-t border-slate-200 p-4">
              <p className="text-sm font-semibold text-slate-900">{user?.full_name}</p>
              <p className="text-xs text-slate-500">{user?.institutional_id}</p>
              <button
                type="button"
                onClick={handleLogout}
                className="mt-3 flex w-full items-center justify-center gap-2 rounded-lg border border-slate-300 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                <LogOut className="h-4 w-4" />
                {t.common.logout}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
