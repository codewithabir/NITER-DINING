import axiosClient from "./axiosClient";

export const adminApi = {
  getDashboard: () => axiosClient.get("/admin/dashboard/").then((r) => r.data),
  getMealTypes: () => axiosClient.get("/meal-types/").then((r) => r.data),

  // Students
  getStudents: (params) =>
    axiosClient.get("/admin/students/", { params }).then((r) => r.data),
  createStudent: (payload) =>
    axiosClient.post("/admin/students/", payload).then((r) => r.data),
  updateStudent: (id, payload) =>
    axiosClient.patch(`/admin/students/${id}/`, payload).then((r) => r.data),
  toggleStudentDining: (id) =>
    axiosClient.post(`/admin/students/${id}/toggle-dining/`).then((r) => r.data),
  getStudentHistory: (id) =>
    axiosClient.get(`/admin/students/${id}/history/`).then((r) => r.data),

  // Batches
  getBatches: (params) =>
    axiosClient.get("/admin/batches/", { params }).then((r) => r.data),
  createBatch: (payload) =>
    axiosClient.post("/admin/batches/", payload).then((r) => r.data),
  updateBatch: (id, payload) =>
    axiosClient.patch(`/admin/batches/${id}/`, payload).then((r) => r.data),

  // Menus
  getMenus: (params) =>
    axiosClient.get("/admin/menus/", { params }).then((r) => r.data),
  createMenu: (payload) =>
    axiosClient.post("/admin/menus/", payload).then((r) => r.data),
  updateMenu: (id, payload) =>
    axiosClient.patch(`/admin/menus/${id}/`, payload).then((r) => r.data),
  publishMenu: (id) =>
    axiosClient.post(`/admin/menus/${id}/publish/`).then((r) => r.data),
  deleteMenu: (id) =>
    axiosClient.delete(`/admin/menus/${id}/`).then((r) => r.data),

  // Deposits & Expenses
  getDeposits: (params) =>
    axiosClient.get("/admin/deposits/", { params }).then((r) => r.data),
  createDeposit: (payload) =>
    axiosClient.post("/admin/deposits/", payload).then((r) => r.data),
  getExpenseCategories: () =>
    axiosClient.get("/admin/expense-categories/").then((r) => r.data),
  getExpenses: (params) =>
    axiosClient.get("/admin/expenses/", { params }).then((r) => r.data),
  createExpense: (formData) =>
    axiosClient
      .post("/admin/expenses/", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      })
      .then((r) => r.data),

  // Financial Reports & Ledger Adjustments
  getFinancialReports: (params) =>
    axiosClient.get("/admin/financial-reports/", { params }).then((r) => r.data),
  finalizeMonth: (year, month) =>
    axiosClient
      .post("/admin/financial-reports/finalize/", { year, month })
      .then((r) => r.data),
  createAdjustment: (payload) =>
    axiosClient
      .post("/admin/transactions/adjustment/", payload)
      .then((r) => r.data),

  // Audit Logs, Settings, Announcements & Staff
  getAuditLogs: (params) =>
    axiosClient.get("/admin/audit-logs/", { params }).then((r) => r.data),
  getSettings: () => axiosClient.get("/admin/settings/").then((r) => r.data),
  updateSettings: (payload) =>
    axiosClient.patch("/admin/settings/", payload).then((r) => r.data),
  getAnnouncements: () =>
    axiosClient.get("/admin/announcements/").then((r) => r.data),
  createAnnouncement: (payload) =>
    axiosClient.post("/admin/announcements/", payload).then((r) => r.data),
  getStaffUsers: () => axiosClient.get("/auth/staff/").then((r) => r.data),
  createStaffUser: (payload) =>
    axiosClient.post("/auth/staff/", payload).then((r) => r.data),
};
