import axiosClient from "./axiosClient";

export const authApi = {
  login: (identifier, password) =>
    axiosClient.post("/auth/login/", { identifier, password }).then((r) => r.data),

  logout: (refresh) =>
    axiosClient.post("/auth/logout/", { refresh }).then((r) => r.data),

  getProfile: () => axiosClient.get("/auth/profile/").then((r) => r.data),

  updateProfile: (payload) =>
    axiosClient.patch("/auth/profile/", payload).then((r) => r.data),

  changePassword: (current_password, new_password) =>
    axiosClient
      .post("/auth/change-password/", { current_password, new_password })
      .then((r) => r.data),
};
