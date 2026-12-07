from rest_framework.throttling import AnonRateThrottle, UserRateThrottle


class LoginRateThrottle(AnonRateThrottle):
    scope = "login"


class QRVerifyRateThrottle(UserRateThrottle):
    scope = "qr_verify"


class MealRequestRateThrottle(UserRateThrottle):
    scope = "meal_request"
