import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { PageSkeleton } from './components/ui/Skeleton';
import { ToastProvider } from './components/ui/ToastContext';
import { AuthProvider, useAuth } from './hooks/AuthContext';
import { I18nProvider } from './i18n/I18nContext';
import { AppShell } from './layouts/AppShell';
import { CounsellorCaseDetailPage } from './pages/counsellor/CounsellorCaseDetailPage';
import { CounsellorCasesPage } from './pages/counsellor/CounsellorCasesPage';
import { CounsellorDashboardPage } from './pages/counsellor/CounsellorDashboardPage';
import { CounsellorFollowupsPage } from './pages/counsellor/CounsellorFollowupsPage';
import { CounsellorInsightsPage } from './pages/counsellor/CounsellorInsightsPage';
import { CounsellorSettingsPage } from './pages/counsellor/CounsellorSettingsPage';
import { AboutPage } from './pages/public/AboutPage';
import { LoginPage } from './pages/public/LoginPage';
import { PrivacyPage } from './pages/public/PrivacyPage';
import { MirrorPage } from './pages/student/MirrorPage';
import { MyPatternPage } from './pages/student/MyPatternPage';
import { ResourcesPage } from './pages/student/ResourcesPage';
import { StudentCaseDetailPage } from './pages/student/StudentCaseDetailPage';
import { StudentCasesPage } from './pages/student/StudentCasesPage';
import { StudentDashboardPage } from './pages/student/StudentDashboardPage';
import { StudentSettingsPage } from './pages/student/StudentSettingsPage';
import { SupportRequestPage } from './pages/student/SupportRequestPage';
import type { UserRole } from './types';

function ProtectedRoute({ allowedRole, children }: { allowedRole: UserRole; children: React.ReactNode }) {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="mx-auto max-w-5xl p-8">
        <PageSkeleton />
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (user.role !== allowedRole) {
    return (
      <Navigate
        to={user.role === 'counsellor' ? '/counsellor/dashboard' : '/student/dashboard'}
        replace
      />
    );
  }

  return <>{children}</>;
}

function RootRedirect() {
  const { user, loading } = useAuth();
  if (loading) return null;
  if (!user) return <Navigate to="/login" replace />;
  return (
    <Navigate
      to={user.role === 'counsellor' ? '/counsellor/dashboard' : '/student/dashboard'}
      replace
    />
  );
}

export function App() {
  return (
    <I18nProvider>
      <ToastProvider>
        <AuthProvider>
          <BrowserRouter>
            <Routes>
              {/* Public Routes */}
              <Route path="/" element={<RootRedirect />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/privacy" element={<PrivacyPage />} />
              <Route path="/about" element={<AboutPage />} />

              {/* Student Routes */}
              <Route
                path="/student"
                element={
                  <ProtectedRoute allowedRole="student">
                    <AppShell />
                  </ProtectedRoute>
                }
              >
                <Route path="dashboard" element={<StudentDashboardPage />} />
                <Route path="my-pattern" element={<MyPatternPage />} />
                <Route path="mirror" element={<MirrorPage />} />
                <Route path="support" element={<SupportRequestPage />} />
                <Route path="cases" element={<StudentCasesPage />} />
                <Route path="cases/:id" element={<StudentCaseDetailPage />} />
                <Route path="resources" element={<ResourcesPage />} />
                <Route path="settings" element={<StudentSettingsPage />} />
              </Route>

              {/* Counsellor Routes */}
              <Route
                path="/counsellor"
                element={
                  <ProtectedRoute allowedRole="counsellor">
                    <AppShell />
                  </ProtectedRoute>
                }
              >
                <Route path="dashboard" element={<CounsellorDashboardPage />} />
                <Route path="cases" element={<CounsellorCasesPage />} />
                <Route path="cases/:id" element={<CounsellorCaseDetailPage />} />
                <Route path="followups" element={<CounsellorFollowupsPage />} />
                <Route path="insights" element={<CounsellorInsightsPage />} />
                <Route path="settings" element={<CounsellorSettingsPage />} />
              </Route>

              <Route path="*" element={<RootRedirect />} />
            </Routes>
          </BrowserRouter>
        </AuthProvider>
      </ToastProvider>
    </I18nProvider>
  );
}

export default App;
