// src/App.jsx
import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { ThemeProvider, CssBaseline, Box, CircularProgress, Typography } from '@mui/material';
import { ThemeModeProvider } from './contexts/ThemeContext';
import { useThemeMode } from './contexts/useThemeMode';
import { NotificationProvider } from './contexts/NotificationContext';
import { AuthProvider } from './contexts/AuthContext';
import { useAuth } from './contexts/useAuth';
import { ConfigProvider } from './contexts/ConfigContext';
import { useConfig } from './contexts/useConfig';
import AuthGuard from './components/AuthGuard';
import Navigation from './components/Navigation';
import Home from './components/Home';
import System from './components/System';
import Devices from './components/Devices';
import WordGames from './components/WordGames';
import PlaidPage from './components/Plaid';
import PackageManager from './components/PackageManager';
import Settings from './components/Settings';
import Profile from './components/Profile';
import Users from './components/Users';
import Secrets from './components/Secrets';
import NotFound from './components/NotFound';
import Files from './components/Files';
import DefaultHomeRedirect from './components/DefaultHomeRedirect';
import './App.css';

import { ReactNode } from 'react';
import { pathToHomeCatalogId, recordHomeRecent } from './utils/homeRecents';

interface ProtectedRouteProps {
  children: ReactNode;
  role: string;
}

function ProtectedRoute({ children, role }: ProtectedRouteProps) {
  const { hasPermission } = useAuth();
  
  if (!hasPermission(role)) {
    return <Navigate to="/home" replace />;
  }
  
  return children;
}

/** Record dashboard page visits into home recents (persisted; Home UI refreshes on remount). */
function HomeRecentsTracker() {
  const location = useLocation();
  const { isAuthenticated } = useAuth();

  useEffect(() => {
    if (!isAuthenticated) return;
    const id = pathToHomeCatalogId(location.pathname);
    if (id) recordHomeRecent(id);
  }, [location.pathname, isAuthenticated]);

  return null;
}

function AppContent() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const { theme } = useThemeMode();
  const location = useLocation();
  const { isAuthenticated, loading: authLoading } = useAuth();
  const { config, loading: configLoading } = useConfig();
  const dashboardHost = config.hostnames.dashboard;
  const isCanonicalHost = !dashboardHost || window.location.hostname === dashboardHost;

  // Get current tab from URL path
  const getCurrentTab = () => {
    const path = location.pathname;
    if (path === '/') return 'home';
    if (path === '/home') return 'home';
    if (path === '/system') return 'system';
    if (path === '/devices') return 'devices';
    if (path === '/wordgames' || path.startsWith('/wordgames/')) return 'wordgames';
    if (path === '/packages') return 'packages';
    if (path === '/files') return 'files';
    if (path === '/plaid') return 'plaid';
    if (path === '/users') return 'users';
    if (path === '/secrets') return 'secrets';
    if (path === '/settings') return 'settings';
    if (path === '/profile') return 'profile';
    return 'home';
  };

  const protectedPaths = [
    '/',
    '/home',
    '/system',
    '/devices',
    '/wordgames',
    '/packages',
    '/files',
    '/plaid',
    '/users',
    '/secrets',
    '/settings',
    '/profile'
  ];

  const isProtected = protectedPaths.some(
    (p) => location.pathname === p || (p !== '/' && location.pathname.startsWith(`${p}/`))
  );

  if (authLoading || configLoading) {
    return (
      <ThemeProvider theme={theme}>
        <CssBaseline />
        <Box
          sx={{
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            minHeight: '100vh',
            bgcolor: 'background.default'
          }}
        >
          <CircularProgress size={60} sx={{ mb: 2 }} />
          <Typography variant="h6" color="text.secondary">
            Loading...
          </Typography>
        </Box>
      </ThemeProvider>
    );
  }

  // Unknown subdomain (or other non-canonical host): show 404 without changing the browser URL
  if (!isCanonicalHost) {
    return (
      <ThemeProvider theme={theme}>
        <CssBaseline />
        <NotFound />
      </ThemeProvider>
    );
  }

  // If the user is not logged in and is visiting an invalid (404) path, show NotFound without login requirement or Navigation
  if (!isAuthenticated && !isProtected) {
    return (
      <ThemeProvider theme={theme}>
        <CssBaseline />
        <NotFound />
      </ThemeProvider>
    );
  }

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <NotificationProvider>
        <AuthGuard>
          <HomeRecentsTracker />
          <Box
          sx={{
            display: 'flex',
            minHeight: '100vh',
            width: '100%',
            boxSizing: 'border-box',
            overflowX: 'hidden'
          }}>
            <Navigation
              activeTab={getCurrentTab()}
              mobileOpen={mobileOpen}
              setMobileOpen={setMobileOpen}
            />
            <Box
              component="main"
              sx={{
                flex: '1 1 0',
                bgcolor: 'background.default',
                minHeight: '100vh',
                width: 'auto',
                minWidth: 0,
                mt: { xs: '56px', sm: '64px', md: 0 }, // Offset for mobile AppBar
                display: 'flex',
                flexDirection: 'column',
                overflowX: 'hidden',
              }}
            >
              <Routes>
                <Route path="/" element={<DefaultHomeRedirect />} />
                <Route path="/home" element={<Home />} />
                <Route path="/system" element={<ProtectedRoute role="dashboard-system-user"><System /></ProtectedRoute>} />
                <Route path="/devices" element={<ProtectedRoute role="dashboard-devices-user"><Devices /></ProtectedRoute>} />
                <Route path="/wordgames" element={<ProtectedRoute role="dashboard-wordgames-user"><WordGames /></ProtectedRoute>} />
                <Route path="/wordgames/:gameName" element={<ProtectedRoute role="dashboard-wordgames-user"><WordGames /></ProtectedRoute>} />
                <Route path="/plaid" element={<PlaidPage />} />
                <Route path="/packages" element={<ProtectedRoute role="dashboard-packages-user"><PackageManager /></ProtectedRoute>} />
                <Route path="/files" element={<Files />} />
                <Route path="/users" element={<ProtectedRoute role="dashboard-users-user"><Users /></ProtectedRoute>} />
                <Route path="/secrets" element={<ProtectedRoute role="dashboard-secrets-user"><Secrets /></ProtectedRoute>} />
                <Route path="/settings" element={<Settings />} />
                <Route path="/profile" element={<Profile />} />
                <Route path="*" element={<NotFound />} />
              </Routes>
            </Box>
          </Box>
        </AuthGuard>
      </NotificationProvider>
    </ThemeProvider>
  );
}

function App() {
  return (
    <ThemeModeProvider>
      <ConfigProvider>
        <AuthProvider>
          <Router>
            <AppContent />
          </Router>
        </AuthProvider>
      </ConfigProvider>
    </ThemeModeProvider>
  );
}

export default App;