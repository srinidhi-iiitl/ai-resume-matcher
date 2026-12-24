import React, { Suspense, lazy } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { ThemeProvider } from './context/ThemeContext'
import { AuthProvider } from './context/AuthContext'
import { AnalysisProvider } from './context/AnalysisContext'
import { AppLayout } from './components/Layout'
import { LoadingSkeleton } from './components/EmptyState'

// Route-level code splitting for faster initial page loads
const LandingPage = lazy(() => import('./pages/LandingPage').then((m) => ({ default: m.LandingPage })))
const DashboardPage = lazy(() => import('./pages/DashboardPage').then((m) => ({ default: m.DashboardPage })))
const AnalyzePage = lazy(() => import('./pages/AnalyzePage').then((m) => ({ default: m.AnalyzePage })))
const SkillGapPage = lazy(() => import('./pages/SkillGapPage').then((m) => ({ default: m.SkillGapPage })))
const OptimizerPage = lazy(() => import('./pages/OptimizerPage').then((m) => ({ default: m.OptimizerPage })))
const ResumeEditorPage = lazy(() => import('./pages/ResumeEditorPage').then((m) => ({ default: m.ResumeEditorPage })))
const AssistantPage = lazy(() => import('./pages/AssistantPage').then((m) => ({ default: m.AssistantPage })))
const InterviewPage = lazy(() => import('./pages/InterviewPage').then((m) => ({ default: m.InterviewPage })))
const CareerPage = lazy(() => import('./pages/CareerPage').then((m) => ({ default: m.CareerPage })))
const JobsPage = lazy(() => import('./pages/JobsPage').then((m) => ({ default: m.JobsPage })))
const CoverLetterPage = lazy(() => import('./pages/CoverLetterPage').then((m) => ({ default: m.CoverLetterPage })))
const ComparePage = lazy(() => import('./pages/ComparePage').then((m) => ({ default: m.ComparePage })))
const HistoryPage = lazy(() => import('./pages/HistoryPage').then((m) => ({ default: m.HistoryPage })))
const ProfilePage = lazy(() => import('./pages/ProfilePage').then((m) => ({ default: m.ProfilePage })))
const SettingsPage = lazy(() => import('./pages/SettingsPage').then((m) => ({ default: m.SettingsPage })))

function PageFallback() {
  return (
    <div className="p-6 max-w-5xl mx-auto">
      <LoadingSkeleton rows={3} />
    </div>
  )
}

export default function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <AnalysisProvider>
          <BrowserRouter>
            <Suspense fallback={<PageFallback />}>
              <Routes>
                <Route path="/" element={<LandingPage />} />
                <Route element={<AppLayout />}>
                  <Route path="/dashboard" element={<DashboardPage />} />
                  <Route path="/analyze" element={<AnalyzePage />} />
                  <Route path="/skills" element={<SkillGapPage />} />
                  <Route path="/optimizer" element={<OptimizerPage />} />
                  <Route path="/editor" element={<ResumeEditorPage />} />
                  <Route path="/assistant" element={<AssistantPage />} />
                  <Route path="/interview" element={<InterviewPage />} />
                  <Route path="/career" element={<CareerPage />} />
                  <Route path="/jobs" element={<JobsPage />} />
                  <Route path="/cover-letter" element={<CoverLetterPage />} />
                  <Route path="/compare" element={<ComparePage />} />
                  <Route path="/history" element={<HistoryPage />} />
                  <Route path="/profile" element={<ProfilePage />} />
                  <Route path="/settings" element={<SettingsPage />} />
                </Route>
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </Suspense>
          </BrowserRouter>
        </AnalysisProvider>
      </AuthProvider>
    </ThemeProvider>
  )
}
