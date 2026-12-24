import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { Layout } from './components/Layout'
import { ProtectedRoute } from './components/ProtectedRoute'
import { AuthProvider } from './contexts/AuthContext'
import { AboutPage } from './pages/AboutPage'
import { AdminAnalyticsPage } from './pages/AdminAnalyticsPage'
import { AdminDashboard } from './pages/AdminDashboard'
import { AdminReviewsPage } from './pages/AdminReviewsPage'
import { AdminSourcesPage } from './pages/AdminSourcesPage'
import { AdminUsersPage } from './pages/AdminUsersPage'
import { ApprovalsPage } from './pages/ApprovalsPage'
import { AuditHistoryPage } from './pages/AuditHistoryPage'
import { CircularsListPage } from './pages/CircularsListPage'
import { CreateCircularPage } from './pages/CreateCircularPage'
import { FacultyDashboard } from './pages/FacultyDashboard'
import { LandingPage } from './pages/LandingPage'
import { LoginPage } from './pages/LoginPage'
import { ProcessingPage } from './pages/ProcessingPage'
import { RegisterPage } from './pages/RegisterPage'
import { SettingsPage } from './pages/SettingsPage'
import { StudentDashboard } from './pages/StudentDashboard'
import { UploadDocumentPage } from './pages/UploadDocumentPage'
import { UserDashboard } from './pages/UserDashboard'
import { VerificationHistoryPage } from './pages/VerificationHistoryPage'
import { VerificationResultPage } from './pages/VerificationResultPage'

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            {/* Public pages */}
            <Route path="/" element={<LandingPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/about" element={<AboutPage />} />
            <Route path="/upload" element={<UploadDocumentPage />} />
            <Route path="/jobs/:jobId" element={<ProcessingPage />} />
            <Route path="/results/:verificationId" element={<VerificationResultPage />} />

            {/* Authenticated user dashboard & history */}
            <Route
              path="/dashboard"
              element={
                <ProtectedRoute allowedRoles={['student', 'faculty', 'admin']}>
                  <UserDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/history"
              element={
                <ProtectedRoute allowedRoles={['student', 'faculty', 'admin']}>
                  <VerificationHistoryPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/settings"
              element={
                <ProtectedRoute allowedRoles={['student', 'faculty', 'admin']}>
                  <SettingsPage />
                </ProtectedRoute>
              }
            />

            {/* Admin platform pages */}
            <Route
              path="/admin"
              element={
                <ProtectedRoute allowedRoles={['admin']}>
                  <AdminDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/admin/sources"
              element={
                <ProtectedRoute allowedRoles={['admin']}>
                  <AdminSourcesPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/admin/reviews"
              element={
                <ProtectedRoute allowedRoles={['admin']}>
                  <AdminReviewsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/admin/users"
              element={
                <ProtectedRoute allowedRoles={['admin']}>
                  <AdminUsersPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/admin/analytics"
              element={
                <ProtectedRoute allowedRoles={['admin']}>
                  <AdminAnalyticsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/audit"
              element={
                <ProtectedRoute allowedRoles={['admin']}>
                  <AuditHistoryPage />
                </ProtectedRoute>
              }
            />

            {/* Preserved v1 signed circular workflow pages */}
            <Route
              path="/faculty"
              element={
                <ProtectedRoute allowedRoles={['faculty']}>
                  <FacultyDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/student"
              element={
                <ProtectedRoute allowedRoles={['student']}>
                  <StudentDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/circulars"
              element={
                <ProtectedRoute allowedRoles={['admin', 'faculty', 'student']}>
                  <CircularsListPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/circulars/new"
              element={
                <ProtectedRoute allowedRoles={['admin', 'faculty']}>
                  <CreateCircularPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/approvals"
              element={
                <ProtectedRoute allowedRoles={['admin', 'faculty']}>
                  <ApprovalsPage />
                </ProtectedRoute>
              }
            />

            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}

export default App
