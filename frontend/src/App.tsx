import { Routes, Route, Navigate } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import Claims from './pages/Claims'
import ClaimDetail from './pages/ClaimDetail'
import SubmitClaim from './pages/SubmitClaim'
import RAGChat from './pages/RAGChat'
import SignInPage from './pages/SignIn'
import SyncPage from './pages/Sync'
import { useAuth } from './context/AuthContext'

function ProtectedLayout() {
  const { user, isLoaded } = useAuth()
  if (!isLoaded) {
    return (
      <div className="flex items-center justify-center h-screen bg-gray-50">
        <span className="w-8 h-8 border-2 border-blue-600/30 border-t-blue-600 rounded-full animate-spin" />
      </div>
    )
  }
  if (!user) return <Navigate to="/sign-in" replace />
  return <Layout />
}

export default function App() {
  return (
    <Routes>
      <Route path="/sign-in" element={<SignInPage />} />
      <Route path="/" element={<ProtectedLayout />}>
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<Dashboard />} />
        <Route path="claims" element={<Claims />} />
        <Route path="claims/:claimId" element={<ClaimDetail />} />
        <Route path="submit" element={<SubmitClaim />} />
        <Route path="chat" element={<RAGChat />} />
        <Route path="sync" element={<SyncPage />} />
      </Route>
    </Routes>
  )
}
