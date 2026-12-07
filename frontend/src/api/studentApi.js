import axiosClient from "./axiosClient";

export const studentApi = {
  getDashboard: () => axiosClient.get("/student/dashboard/").then((r) => r.data),
  getMealTypes: () => axiosClient.get("/meal-types/").then((r) => r.data),
  getMenus: (params) =>
    axiosClient.get("/student/menu/", { params }).then((r) => r.data),
  getMealRequests: (params) =>
    axiosClient.get("/student/meal-requests/", { params }).then((r) => r.data),
  createMealRequest: (payload) =>
    axiosClient.post("/student/meal-requests/", payload).then((r) => r.data),
  cancelMealRequest: (id) =>
    axiosClient.post(`/student/meal-requests/${id}/cancel/`).then((r) => r.data),
  getActiveQRs: () => axiosClient.get("/student/active-qr/").then((r) => r.data),
  getMealHistory: (params) =>
    axiosClient.get("/student/meal-history/", { params }).then((r) => r.data),
  getBalance: () => axiosClient.get("/student/balance/").then((r) => r.data),
  getTransactions: (params) =>
    axiosClient.get("/student/transactions/", { params }).then((r) => r.data),
};
