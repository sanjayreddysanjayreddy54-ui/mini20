import React from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider } from "./AuthContext";
import { AssistantProvider } from "./AssistantContext";
import { ThemeProvider } from "./ThemeContext";
import { LanguageProvider } from "./LanguageContext";
import { NotificationProvider } from "./NotificationContext";
import MainLayout from "./MainLayout";
import HomePage from "./HomePage";
import LoginPage from "./LoginPage";
import RegisterPage from "./RegisterPage";
import DashboardPage from "./DashboardPage";
import DatasetsPage from "./DatasetsPage";
import DatasetProfilePage from "./DatasetProfilePage";
import DatasetPreviewPage from "./DatasetPreviewPage";
import DatasetViewPage from "./DatasetViewPage";
import DatasetDashboardPage from "./DatasetDashboardPage";
import ProtectedRoute from "./ProtectedRoute";
import { useHealthCheck } from "./useHealthCheck";

function AppContent() {
  const { data, loading, error, refetch } = useHealthCheck();
  const isConnected = !loading && !error && data?.status === "healthy";

  return (
    <MainLayout isConnected={isConnected} loading={loading} version={data?.version}>
      <Routes>
        <Route
          path="/"
          element={
            <HomePage
              healthData={data}
              loading={loading}
              error={error}
              onRefetch={refetch}
            />
          }
        />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route
          path="/dashboard"
          element={
            <ProtectedRoute>
              <DashboardPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/datasets"
          element={
            <ProtectedRoute>
              <DatasetsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/datasets/:id/profile"
          element={
            <ProtectedRoute>
              <DatasetProfilePage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/datasets/:id/preview"
          element={
            <ProtectedRoute>
              <DatasetPreviewPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/datasets/:id/view"
          element={
            <ProtectedRoute>
              <DatasetViewPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/datasets/:id/dashboard"
          element={
            <ProtectedRoute>
              <DatasetDashboardPage />
            </ProtectedRoute>
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </MainLayout>
  );
}

export function App() {
  return (
    <ThemeProvider>
      <LanguageProvider>
        <BrowserRouter>
          <AuthProvider>
            <NotificationProvider>
              <AssistantProvider>
                <AppContent />
              </AssistantProvider>
            </NotificationProvider>
          </AuthProvider>
        </BrowserRouter>
      </LanguageProvider>
    </ThemeProvider>
  );
}

export default App;
