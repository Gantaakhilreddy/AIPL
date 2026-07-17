import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import ProtectedRoute from './components/ProtectedRoute';
import Sidebar from './components/Sidebar';
import LoginPage from './pages/LoginPage';
import DashboardPage from './pages/DashboardPage';
import RoadmapPage from './pages/RoadmapPage';
import MentorPage from './pages/MentorPage';
import QuizPage from './pages/QuizPage';
import AnalyticsPage from './pages/AnalyticsPage';
import CalendarPage from './pages/CalendarPage';
import GamificationPage from './pages/GamificationPage';
import ExportPage from './pages/ExportPage';
import './index.css';

function AppLayout({ children }) {
  return (
    <div className="flex min-h-screen bg-[#131314] font-['Inter',sans-serif]">
      <Sidebar />
      <main className="flex-1 lg:ml-72 min-h-screen">{children}</main>
    </div>
  );
}

function ProtectedPage({ children }) {
  return (
    <ProtectedRoute>
      <AppLayout>{children}</AppLayout>
    </ProtectedRoute>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/dashboard" element={<ProtectedPage><DashboardPage /></ProtectedPage>} />
          <Route path="/roadmap" element={<ProtectedPage><RoadmapPage /></ProtectedPage>} />
          <Route path="/mentor" element={<ProtectedPage><MentorPage /></ProtectedPage>} />
          <Route path="/quiz" element={<ProtectedPage><QuizPage /></ProtectedPage>} />
          <Route path="/analytics" element={<ProtectedPage><AnalyticsPage /></ProtectedPage>} />
          <Route path="/calendar" element={<ProtectedPage><CalendarPage /></ProtectedPage>} />
          <Route path="/gamification" element={<ProtectedPage><GamificationPage /></ProtectedPage>} />
          <Route path="/export" element={<ProtectedPage><ExportPage /></ProtectedPage>} />
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
