import { Suspense, lazy } from "react";
import { Routes, Route, Navigate } from "react-router-dom";
import ProtectedRoute from "./ProtectedRoute";
import { useAuth } from "../context/AuthContext";
import {
  ADMIN_STAFF_ROLES,
  ROLES,
  SCANNER_ROLES,
  getHomePathForRole,
} from "../utils/constants";
import { LoadingSpinner } from "../components/common/UIPrimitives";

import LoginPage from "../pages/auth/LoginPage";
import StudentLayout from "../layouts/StudentLayout";
import AdminLayout from "../layouts/AdminLayout";

// Pages are lazy-loaded so each portal only downloads its own code
// (students never download Recharts admin analytics or the camera scanner library).
const StudentDashboard = lazy(() => import("../pages/student/StudentDashboard"));
const StudentMenuPage = lazy(() => import("../pages/student/StudentMenuPage"));
const MealRequestPage = lazy(() => import("../pages/student/MealRequestPage"));
const ActiveQRPage = lazy(() => import("../pages/student/ActiveQRPage"));
const MealHistoryPage = lazy(() => import("../pages/student/MealHistoryPage"));
const StudentFinancePage = lazy(() => import("../pages/student/StudentFinancePage"));

const AdminDashboard = lazy(() => import("../pages/admin/AdminDashboard"));
const StudentsPage = lazy(() => import("../pages/admin/StudentsPage"));
const BatchesPage = lazy(() => import("../pages/admin/BatchesPage"));
const MenusPage = lazy(() => import("../pages/admin/MenusPage"));
const MealRequestsPage = lazy(() => import("../pages/admin/MealRequestsPage"));
const ManualMealEntryPage = lazy(() => import("../pages/admin/ManualMealEntryPage"));
const DepositsPage = lazy(() => import("../pages/admin/DepositsPage"));
const ExpensesPage = lazy(() => import("../pages/admin/ExpensesPage"));
const FinancialReportsPage = lazy(() => import("../pages/admin/FinancialReportsPage"));
const AuditLogsPage = lazy(() => import("../pages/admin/AuditLogsPage"));
const SettingsPage = lazy(() => import("../pages/admin/SettingsPage"));

const QRScannerPage = lazy(() => import("../pages/scanner/QRScannerPage"));

function HomeRedirect() {
  const { user, loading, isAuthenticated } = useAuth();
  if (loading) return null;
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return <Navigate to={getHomePathForRole(user.role)} replace />;
}

export default function AppRoutes() {
  return (
    <Suspense fallback={<LoadingSpinner label="Loading page..." />}>
    <Routes>
      <Route path="/" element={<HomeRedirect />} />
      <Route path="/login" element={<LoginPage />} />

      {/* Student Portal */}
      <Route
        path="/student"
        element={
          <ProtectedRoute allowedRoles={[ROLES.STUDENT]}>
            <StudentLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<StudentDashboard />} />
        <Route path="menu" element={<StudentMenuPage />} />
        <Route path="requests" element={<MealRequestPage />} />
        <Route path="qr" element={<ActiveQRPage />} />
        <Route path="history" element={<MealHistoryPage />} />
        <Route path="finance" element={<StudentFinancePage />} />
      </Route>

      {/* Admin & Manager Portal */}
      <Route
        path="/admin"
        element={
          <ProtectedRoute allowedRoles={ADMIN_STAFF_ROLES}>
            <AdminLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<AdminDashboard />} />
        <Route path="students" element={<StudentsPage />} />
        <Route path="batches" element={<BatchesPage />} />
        <Route path="menus" element={<MenusPage />} />
        <Route path="meal-requests" element={<MealRequestsPage />} />
        <Route path="manual-meal" element={<ManualMealEntryPage />} />
        <Route path="deposits" element={<DepositsPage />} />
        <Route path="expenses" element={<ExpensesPage />} />
        <Route path="reports" element={<FinancialReportsPage />} />
        <Route path="audit-logs" element={<AuditLogsPage />} />
        <Route
          path="settings"
          element={
            <ProtectedRoute allowedRoles={[ROLES.SUPER_ADMIN]}>
              <SettingsPage />
            </ProtectedRoute>
          }
        />
      </Route>

      {/* Mobile PWA QR Scanner */}
      <Route
        path="/scanner"
        element={
          <ProtectedRoute allowedRoles={SCANNER_ROLES}>
            <QRScannerPage />
          </ProtectedRoute>
        }
      />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
    </Suspense>
  );
}
