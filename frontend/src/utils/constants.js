export const ROLES = {
  SUPER_ADMIN: "SUPER_ADMIN",
  DINING_MANAGER: "DINING_MANAGER",
  ACCOUNTANT: "ACCOUNTANT",
  MEAL_MANAGER: "MEAL_MANAGER",
  STUDENT: "STUDENT",
};

export const ADMIN_STAFF_ROLES = [
  ROLES.SUPER_ADMIN,
  ROLES.DINING_MANAGER,
  ROLES.ACCOUNTANT,
  ROLES.MEAL_MANAGER,
];

export const SCANNER_ROLES = [
  ROLES.SUPER_ADMIN,
  ROLES.DINING_MANAGER,
  ROLES.MEAL_MANAGER,
];

export function getHomePathForRole(role) {
  if (role === ROLES.STUDENT) return "/student";
  if (ADMIN_STAFF_ROLES.includes(role)) return "/admin";
  return "/login";
}
