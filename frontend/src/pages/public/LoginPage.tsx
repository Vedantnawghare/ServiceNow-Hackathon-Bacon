import React, { useEffect, useState } from 'react';
import { Eye, EyeOff, Lock, ShieldCheck, UserCheck } from 'lucide-react';
import { Link, useNavigate } from 'react-router-dom';
import { BeaconLogo } from '../../components/ui/BeaconLogo';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card, CardContent } from '../../components/ui/Card';
import { LanguageSelector } from '../../components/ui/LanguageSelector';
import { useAuth } from '../../hooks/AuthContext';
import { useI18n } from '../../i18n/I18nContext';
import { api, ApiError } from '../../services/api';

export function LoginPage() {
  const { user, login } = useAuth();
  const { t } = useI18n();
  const navigate = useNavigate();

  const [identifier, setIdentifier] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [ssoInfo, setSsoInfo] = useState<{ sso_enabled: boolean; demo_mode: boolean } | null>(null);

  useEffect(() => {
    if (user) {
      navigate(user.role === 'counsellor' ? '/counsellor/dashboard' : '/student/dashboard', { replace: true });
    }
  }, [user, navigate]);

  useEffect(() => {
    api.getSsoStatus().then(setSsoInfo).catch(() => {});
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!identifier.trim() || !password) {
      setError('Please enter both your institutional ID/email and password.');
      return;
    }
    setSubmitting(true);
    try {
      const profile = await login(identifier.trim(), password, rememberMe);
      navigate(profile.role === 'counsellor' ? '/counsellor/dashboard' : '/student/dashboard', { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t.common.errorGeneric);
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemoAccount = (id: string, pw: string) => {
    setIdentifier(id);
    setPassword(pw);
    setError(null);
  };

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      <div className="bg-[#0F2942] px-4 py-1.5 text-center text-[11px] font-medium text-slate-200">
        {t.brand.syntheticBanner}
      </div>

      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <BeaconLogo />
          <div className="flex items-center gap-3">
            <Link to="/about" className="hidden sm:inline text-sm font-medium text-slate-600 hover:text-slate-900">
              {t.common.aboutLink}
            </Link>
            <Link to="/privacy" className="hidden sm:inline text-sm font-medium text-slate-600 hover:text-slate-900">
              {t.common.privacyLink}
            </Link>
            <LanguageSelector />
          </div>
        </div>
      </header>

      <main className="mx-auto flex w-full max-w-5xl flex-1 items-center px-4 py-8 sm:px-6">
        <div className="grid w-full gap-8 lg:grid-cols-12 items-start">
          {/* Institutional Context Panel */}
          <div className="lg:col-span-5 space-y-5 pt-2">
            <Badge tone="teal">
              <ShieldCheck className="h-3.5 w-3.5" />
              {t.brand.university}
            </Badge>
            <h1 className="text-3xl font-bold tracking-tight text-[#0F2942] leading-tight">
              {t.brand.name}
            </h1>
            <p className="text-base font-medium text-teal-800">{t.brand.tagline}</p>
            <p className="text-sm leading-relaxed text-slate-600">
              BEACON notices meaningful shifts in a student&apos;s own academic routine, checks in privately
              before challenges escalate, and connects students to authorised human advisers through
              consent-controlled ServiceNow case routing.
            </p>

            <div className="rounded-xl border border-slate-200 bg-white p-4 space-y-2.5 text-xs text-slate-600">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-slate-800">{t.auth.ssoHeading}</span>
                <Badge tone={ssoInfo?.sso_enabled ? 'green' : 'neutral'}>
                  {ssoInfo?.sso_enabled ? 'Active' : 'Prototype Mode'}
                </Badge>
              </div>
              <p>{ssoInfo?.sso_enabled ? t.auth.ssoAvailable : t.auth.ssoUnavailableDemo}</p>
              <p className="text-slate-500">{t.auth.noPublicReg}</p>
            </div>
          </div>

          {/* Login Form Card */}
          <div className="lg:col-span-7 space-y-4">
            <Card>
              <CardContent className="p-6 sm:p-8 space-y-5">
                <div>
                  <h2 className="text-xl font-bold text-[#0F2942]">{t.auth.title}</h2>
                  <p className="mt-1 text-sm text-slate-600">{t.auth.subtitle}</p>
                </div>

                {error && (
                  <div
                    role="alert"
                    className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
                  >
                    {error}
                  </div>
                )}

                <form onSubmit={handleSubmit} className="space-y-4">
                  <div>
                    <label htmlFor="identifier" className="block text-sm font-medium text-slate-800 mb-1.5">
                      {t.auth.identifierLabel}
                    </label>
                    <input
                      id="identifier"
                      type="text"
                      autoComplete="username"
                      value={identifier}
                      onChange={(e) => setIdentifier(e.target.value)}
                      placeholder={t.auth.identifierPlaceholder}
                      className="w-full min-h-[44px] rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-600/20"
                    />
                  </div>

                  <div>
                    <label htmlFor="password" className="block text-sm font-medium text-slate-800 mb-1.5">
                      {t.auth.passwordLabel}
                    </label>
                    <div className="relative">
                      <input
                        id="password"
                        type={showPassword ? 'text' : 'password'}
                        autoComplete="current-password"
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        placeholder={t.auth.passwordPlaceholder}
                        className="w-full min-h-[44px] rounded-lg border border-slate-300 px-3.5 py-2.5 pr-11 text-sm text-slate-900 placeholder:text-slate-400 focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-600/20"
                      />
                      <button
                        type="button"
                        onClick={() => setShowPassword((v) => !v)}
                        aria-label={showPassword ? t.auth.hidePassword : t.auth.showPassword}
                        className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded-md p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-800"
                      >
                        {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                      </button>
                    </div>
                  </div>

                  <div className="flex items-center justify-between gap-2">
                    <label className="inline-flex items-center gap-2 text-sm text-slate-700 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={rememberMe}
                        onChange={(e) => setRememberMe(e.target.checked)}
                        className="h-4 w-4 rounded border-slate-300 text-teal-700 focus:ring-teal-600"
                      />
                      <span>{t.auth.rememberMe}</span>
                    </label>
                  </div>

                  <Button type="submit" disabled={submitting} className="w-full" size="lg">
                    <Lock className="h-4 w-4" />
                    {submitting ? t.auth.signingIn : t.auth.signInBtn}
                  </Button>
                </form>

                <p className="rounded-lg bg-slate-50 border border-slate-200 px-3.5 py-2.5 text-xs text-slate-600">
                  {t.auth.forgotHelp}
                </p>
              </CardContent>
            </Card>

            {/* Clearly Distinguished Seeded Demo Credentials */}
            {(!ssoInfo || ssoInfo.demo_mode) && (
              <Card className="border-teal-200 bg-teal-50/40">
                <CardContent className="p-4 sm:p-5 space-y-3">
                  <div className="flex items-center gap-2">
                    <UserCheck className="h-4 w-4 text-teal-700" />
                    <h3 className="text-sm font-semibold text-[#0F2942]">{t.auth.demoBoxTitle}</h3>
                  </div>
                  <p className="text-xs text-slate-600">{t.auth.demoBoxDesc}</p>
                  <div className="grid gap-2.5 sm:grid-cols-2">
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => fillDemoAccount('UNI2024001', 'BeaconStudent!2025')}
                      className="justify-start text-left"
                    >
                      {t.auth.demoStudentBtn}
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => fillDemoAccount('ADV202401', 'BeaconAdviser!2025')}
                      className="justify-start text-left"
                    >
                      {t.auth.demoCounsellorBtn}
                    </Button>
                  </div>
                </CardContent>
              </Card>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
