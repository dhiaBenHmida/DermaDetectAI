import { FC, useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { CssBaseline } from '@mui/material';
import { HomePage } from './pages/HomePage';
import { AnalysisPage } from './pages/AnalysisPage';
import { NotFoundPage } from './pages/NotFoundPage';
import { LoginPage } from './pages/LoginPage';
import { HistoryPage } from './pages/HistoryPage';
import AdminDashboard from './pages/AdminDashboard';
import DoctorDashboard from './pages/DoctorDashboard';
import SuperAdminDashboard from './pages/SuperAdminDashboard';
import DebugPage from './pages/DebugPage';
import { Layout } from './components/Layout';
import { InstallPWA } from './components/InstallPWA';
import { SplashScreen } from './components/SplashScreen';
import { ModelLoadingProvider } from './contexts/ModelLoadingContext';
import { ThemeProvider } from './contexts/ThemeContext';
import apiService from './services/api';

// Auth route wrapper that requires login
const ProtectedRoute: FC<{ children: React.ReactNode }> = ({ children }) => {
  const isAuthenticated = !!localStorage.getItem('auth_token');
  
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }
  
  return <>{children}</>;
};

// Admin-only route wrapper
const AdminRoute: FC<{ children: React.ReactNode }> = ({ children }) => {
  const isAuthenticated = !!localStorage.getItem('auth_token');
  const isAdmin = apiService.isAdmin();
  
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }
  
  if (!isAdmin) {
    return <Navigate to="/unauthorized" replace />;
  }
  
  return <>{children}</>;
};

// Doctor or Admin route wrapper
const DoctorRoute: FC<{ children: React.ReactNode }> = ({ children }) => {
  const isAuthenticated = !!localStorage.getItem('auth_token');
  const isDoctor = apiService.isDoctor();
  const isAdmin = apiService.isAdmin();
  
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }
  
  if (!isDoctor && !isAdmin) {
    return <Navigate to="/unauthorized" replace />;
  }
  
  return <>{children}</>;
};

// Super Admin route wrapper
const SuperAdminRoute: FC<{ children: React.ReactNode }> = ({ children }) => {
  const isAuthenticated = !!localStorage.getItem('auth_token');
  const isSuperAdmin = apiService.isSuperAdmin();
  
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }
  
  if (!isSuperAdmin) {
    return <Navigate to="/unauthorized" replace />;
  }
  
  return <>{children}</>;
};

// Role-based redirect component
const RoleBasedRedirect: FC = () => {
  const isSuperAdmin = apiService.isSuperAdmin();
  const isAdmin = apiService.isAdmin();
  const isDoctor = apiService.isDoctor();
  
  if (isSuperAdmin) {
    return <Navigate to="/super-admin" replace />;
  } else if (isAdmin) {
    return <Navigate to="/admin" replace />;
  } else if (isDoctor) {
    return <Navigate to="/doctor" replace />;
  } else {
    return <Navigate to="/login" replace />;
  }
};

const App: FC = () => {
  const [showSplash, setShowSplash] = useState(true);

  // Determine if this is a PWA launch
  useEffect(() => {
    // Check if running as standalone PWA
    const isStandalone = window.matchMedia('(display-mode: standalone)').matches || 
                         (window.navigator as any).standalone;
    
    // For demo purposes, we'll just show splash briefly in either case
    setShowSplash(true);
  }, []);

  const handleSplashFinished = () => {
    setShowSplash(false);
  };

  return (
    <ThemeProvider>
      <CssBaseline />
      <ModelLoadingProvider>
        {showSplash && <SplashScreen onFinished={handleSplashFinished} />}
        {!showSplash && (
          <Router basename="/DermaDetectAIskinai">
            <Layout>
              <Routes>
                <Route path="/" element={<HomePage />} />
                <Route path="/analysis" element={<AnalysisPage />} />
                <Route path="/analyze" element={<Navigate to="/analysis" replace />} />
                <Route path="/login" element={<LoginPage />} />
                
                {/* Dashboard Routes */}
                <Route path="/dashboard" element={<RoleBasedRedirect />} />
                <Route path="/super-admin" element={
                  <SuperAdminRoute>
                    <SuperAdminDashboard />
                  </SuperAdminRoute>
                } />
                <Route path="/debug" element={
                  <SuperAdminRoute>
                    <DebugPage />
                  </SuperAdminRoute>
                } />
                <Route path="/admin" element={
                  <AdminRoute>
                    <AdminDashboard />
                  </AdminRoute>
                } />
                <Route path="/doctor" element={
                  <DoctorRoute>
                    <DoctorDashboard />
                  </DoctorRoute>
                } />
                
                {/* Protected Routes */}
                <Route path="/history" element={
                  <ProtectedRoute>
                    <HistoryPage />
                  </ProtectedRoute>
                } />
                <Route path="/analysis/:id" element={
                  <ProtectedRoute>
                    <AnalysisPage />
                  </ProtectedRoute>
                } />
                
                {/* Unauthorized Route */}
                <Route path="/unauthorized" element={
                  <div style={{ 
                    display: 'flex', 
                    justifyContent: 'center', 
                    alignItems: 'center', 
                    height: '100vh',
                    flexDirection: 'column',
                    gap: '20px'
                  }}>
                    <h2>Access Denied</h2>
                    <p>You don't have permission to access this page.</p>
                    <button onClick={() => window.location.href = '/DermaDetectAIskinai/login'}>
                      Go to Login
                    </button>
                  </div>
                } />
                
                <Route path="*" element={<NotFoundPage />} />
              </Routes>
              <InstallPWA />
            </Layout>
          </Router>
        )}
      </ModelLoadingProvider>
    </ThemeProvider>
  );
};

export default App;
