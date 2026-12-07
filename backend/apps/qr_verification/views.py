from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsMealManager, IsStudent
from apps.core.throttling import QRVerifyRateThrottle

from .models import MealToken, MealVerificationLog
from .serializers import MealVerificationLogSerializer, VerifyQRSerializer
from .services import get_student_active_qr_payload, verify_qr_token


class StudentActiveQRView(APIView):
    """
    Returns all currently ACTIVE, non-expired QR codes belonging strictly
    to the authenticated student (derived from request.user).
    """

    permission_classes = [IsStudent]

    def get(self, request):
        student = getattr(request.user, "student_profile", None)
        if student is None:
            return Response(
                {"detail": "Student profile not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        tokens = (
            MealToken.objects.filter(
                meal_request__student=student,
                status=MealToken.Status.ACTIVE,
            )
            .select_related("meal_request", "meal_request__meal_type")
            .order_by("meal_request__meal_date", "meal_request__meal_type_id")
        )

        active_qrs = []
        for token in tokens:
            payload = get_student_active_qr_payload(token)
            if payload:
                active_qrs.append(payload)

        return Response({"active_qrs": active_qrs})


class ManagerVerifyQRView(APIView):
    """
    Atomic QR scan verification endpoint for the Android Mobile PWA Scanner.
    """

    permission_classes = [IsMealManager]
    throttle_classes = [QRVerifyRateThrottle]

    def post(self, request):
        serializer = VerifyQRSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        _, http_status, payload = verify_qr_token(
            raw_token=serializer.validated_data["token"],
            scanned_by=request.user,
            request=request,
        )
        return Response(payload, status=http_status)


class ManagerVerificationHistoryView(generics.ListAPIView):
    """Recent QR verification attempts (both successful and rejected) for managers."""

    permission_classes = [IsMealManager]
    serializer_class = MealVerificationLogSerializer
    filterset_fields = ("outcome",)
    search_fields = (
        "meal_record__student__student_id",
        "meal_record__student__user__full_name",
        "scanned_by__full_name",
    )

    def get_queryset(self):
        return MealVerificationLog.objects.select_related(
            "scanned_by",
            "meal_record__student__user",
            "meal_record__meal_type",
            "meal_token__meal_request__student__user",
            "meal_token__meal_request__meal_type",
        ).order_by("-attempted_at")
