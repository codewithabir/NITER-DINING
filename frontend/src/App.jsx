import React from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth, homeForRole } from "./lib/auth";
import { ToastProvider } from "./components/Toast";
import Login from "./pages/Login.jsx";
import NotFound from "./pages/NotFound.jsx";

// Student pages
import StudentLayout from "./pages/student/StudentLayout.jsx";
import StudentOnboarding from "./pages/student/Onboarding.jsx";
import StudentDashboard from "./pages/student/Dashboard.jsx";
import StudentMenu from "./pages/student/Menu.jsx";
import StudentRequests from "./pages/student/Requests.jsx";
import StudentQr from "./pages/student/Qr.jsx";
import StudentHistory from "./pages/student/History.jsx";
import StudentWallet from "./pages/student/Wallet.jsx";

// Admin pages
import AdminLogin from "./pages/admin/AdminLogin.jsx";
import AdminLayout from "./pages/admin/AdminLayout.jsx";
import AdminDashboard from "./pages/admin/Dashboard.jsx";
import Students from "./pages/admin/Students.jsx";
import Batches from "./pages/admin/Batches.jsx";
import Menus from "./pages/admin/Menus.jsx";
import Requests from "./pages/admin/Requests.jsx";
import Scanner from "./pages/admin/Scanner.jsx";
import ManualEntry from "./pages/admin/ManualEntry.jsx";
import Deposits from "./pages/admin/Deposits.jsx";
import Expenses from "./pages/admin/Expenses.jsx";
import Reports from "./pages/admin/Reports.jsx";
import AuditLogs from "./pages/admin/AuditLogs.jsx";

const ADMIN_ROLES = ["super_admin", "manager", "accountant", "meal_manager"];

function RoleHome() {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-10 text-center">Loading…</div>;
  if (!user) return <Navigate to="/login" replace />;
  return <Navigate to={homeForRole(user)} replace />;
}

function StudentGuard({ children }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-10 text-center">Loading…</div>;
  if (!user) return <Navigate to="/login" replace />;
  if (user.role !== "student") return <Navigate to="/admin" replace />;
  if (user.needs_onboarding) return <Navigate to="/student/onboarding" replace />;
  return children;
}

function OnboardingGuard({ children }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-10 text-center">Loading…</div>;
  if (!user) return <Navigate to="/login" replace />;
  if (user.role !== "student") return <Navigate to="/admin" replace />;
  if (!user.needs_onboarding) return <Navigate to="/student" replace />;
  return children;
}

function AdminGuard({ children }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-10 text-center">Loading…</div>;
  if (!user) return <AdminLogin />;
  if (!ADMIN_ROLES.includes(user.role)) return <Navigate to="/student" replace />;
  return children;
}

function AdminLoginRoute() {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-10 text-center">Loading…</div>;
  if (user && ADMIN_ROLES.includes(user.role)) return <Navigate to="/admin" replace />;
  if (user && user.role === "student") return <Navigate to={homeForRole(user)} replace />;
  return <AdminLogin />;
}

export default function App() {
  return (
    <ToastProvider>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/admin/login" element={<AdminLoginRoute />} />
        <Route path="/" element={<RoleHome />} />

        <Route
          path="/student/onboarding"
          element={
            <OnboardingGuard>
              <StudentOnboarding />
            </OnboardingGuard>
          }
        />

        <Route
          path="/student"
          element={
            <StudentGuard>
              <StudentLayout />
            </StudentGuard>
          }
        >
          <Route index element={<StudentDashboard />} />
          <Route path="menu" element={<StudentMenu />} />
          <Route path="requests" element={<StudentRequests />} />
          <Route path="qr" element={<StudentQr />} />
          <Route path="history" element={<StudentHistory />} />
          <Route path="wallet" element={<StudentWallet />} />
        </Route>

        <Route
          path="/admin"
          element={
            <AdminGuard>
              <AdminLayout />
            </AdminGuard>
          }
        >
          <Route index element={<AdminDashboard />} />
          <Route path="students" element={<Students />} />
          <Route path="batches" element={<Batches />} />
          <Route path="menus" element={<Menus />} />
          <Route path="requests" element={<Requests />} />
          <Route path="scanner" element={<Scanner />} />
          <Route path="manual" element={<ManualEntry />} />
          <Route path="deposits" element={<Deposits />} />
          <Route path="expenses" element={<Expenses />} />
          <Route path="reports" element={<Reports />} />
          <Route path="audit" element={<AuditLogs />} />
        </Route>

        <Route path="*" element={<NotFound />} />
      </Routes>
    </ToastProvider>
  );
}
