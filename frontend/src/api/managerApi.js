import axiosClient from "./axiosClient";

export const managerApi = {
  getDashboard: () => axiosClient.get("/manager/dashboard/").then((r) => r.data),
  getMealRequests: (params) =>
    axiosClient.get("/manager/meal-requests/", { params }).then((r) => r.data),
  approveRequest: (id) =>
    axiosClient.post(`/manager/meal-requests/${id}/approve/`).then((r) => r.data),
  rejectRequest: (id, reason = "") =>
    axiosClient
      .post(`/manager/meal-requests/${id}/reject/`, { reason })
      .then((r) => r.data),
  cancelRequest: (id) =>
    axiosClient.post(`/manager/meal-requests/${id}/cancel/`).then((r) => r.data),
  reissueToken: (id) =>
    axiosClient
      .post(`/manager/meal-requests/${id}/reissue-token/`)
      .then((r) => r.data),
  revokeToken: (id) =>
    axiosClient
      .post(`/manager/meal-requests/${id}/revoke-token/`)
      .then((r) => r.data),
  verifyQR: (token) =>
    axiosClient.post("/manager/verify-qr/", { token }).then((r) => r.data),
  manualMealEntry: (payload) =>
    axiosClient.post("/manager/manual-meal-entry/", payload).then((r) => r.data),
  getVerificationHistory: (params) =>
    axiosClient
      .get("/manager/verification-history/", { params })
      .then((r) => r.data),
};
