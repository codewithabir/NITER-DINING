import React from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./lib/auth";
import { ToastProvider } from "./components/Toast";
import Login from "./pages/Login.jsx";
import NotFound from "./pages/NotFound.jsx";

// Student pages
import StudentLayout from "./pages/student/StudentLayout.jsx";
import StudentDashboard from "./pages/student/Dashboard.jsx";
import StudentMenu from "./pages/student/Menu.jsx";
import StudentRequests from "./pages/student/Requests.jsx";
import StudentQr from "./pages/student/Qr.jsx";
import StudentHistory from "./pages/student/History.jsx";
import StudentWallet from "./pages/student/Wallet.jsx";

// Admin pages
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

function RoleHome() {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-10 text-center">Loading…</div>;
  if (!user) return <Navigate to="/login" replace />;
  return <Navigate to={user.role === "student" ? "/student" : "/admin"} replace />;
}

function Guard({ roles, children }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-10 text-center">Loading…</div>;
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(user.role)) return <Navigate to="/" replace />;
  return children;
}

export default function App() {
  return (
    <ToastProvider>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/" element={<RoleHome />} />

        <Route path="/student" element={<Guard roles={["student"]}><StudentLayout /></Guard>}>
          <Route index element={<StudentDashboard />} />
          <Route path="menu" element={<StudentMenu />} />
          <Route path="requests" element={<StudentRequests />} />
          <Route path="qr" element={<StudentQr />} />
          <Route path="history" element={<StudentHistory />} />
          <Route path="wallet" element={<StudentWallet />} />
        </Route>

        <Route path="/admin" element={<Guard roles={["super_admin","manager","accountant","meal_manager"]}><AdminLayout /></Guard>}>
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
