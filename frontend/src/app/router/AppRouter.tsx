
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'

import ProtectedRoute from '../../features/auth/ProtectedRoute'
import LoginPage from '../../features/auth/LoginPage'
import DashboardPage from '../../features/dashboard/DashboardPage'
import KnowledgeChatPage from '../../features/knowledge/KnowledgeChatPage'
import DocumentsPage from '../../features/documents/DocumentsPage'
import UsersPage from '../../features/users/UsersPage'
import RetrievalExplorerPage from '../../features/retrieval/RetrievalExplorerPage'
import EvaluationPage from '../../features/evaluation/EvaluationPage'
import AppLayout from '../../layouts/AppLayout'

export default function AppRouter() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />

        <Route element={<ProtectedRoute />}>
          <Route element={<AppLayout />}>
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/knowledge" element={<KnowledgeChatPage />} />
            <Route path="/documents" element={<DocumentsPage />} />
            <Route path="/users" element={<UsersPage />} />
            <Route path="/retrieval" element={<RetrievalExplorerPage />} />
            <Route path="/evaluation" element={<EvaluationPage />} />
          </Route>
        </Route>

        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
