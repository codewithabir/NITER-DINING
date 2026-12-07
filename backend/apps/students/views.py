from django.db.models import Count, Q
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.audit.services import log_audit_event
from apps.core.permissions import IsAnyAdminStaff, IsDiningManager, IsSuperAdmin
from apps.finance.services import get_student_financial_summary
from apps.meals.models import MealRecord

from .models import Batch, Student
from .serializers import (
    BatchSerializer,
    StudentCreateUpdateSerializer,
    StudentListSerializer,
)


class BatchViewSet(viewsets.ModelViewSet):
    serializer_class = BatchSerializer
    search_fields = ("name", "code", "department")
    filterset_fields = ("is_active", "intake_year")

    def get_permissions(self):
        if self.action in ("list", "retrieve", "stats"):
            return [IsAnyAdminStaff()]
        return [IsDiningManager()]

    def get_queryset(self):
        return Batch.objects.annotate(
            student_count=Count("students", distinct=True),
            active_student_count=Count(
                "students", filter=Q(students__dining_active=True), distinct=True
            ),
        ).order_by("-intake_year", "name")

    def perform_create(self, serializer):
        instance = serializer.save()
        log_audit_event(
            actor=self.request.user,
            action="CREATE_BATCH",
            target_table="batches",
            target_id=instance.pk,
            new_values={"name": instance.name, "code": instance.code},
            request=self.request,
        )

    @action(detail=True, methods=["get"])
    def stats(self, request, pk=None):
        batch = self.get_object()
        total_meals = MealRecord.objects.filter(student__batch=batch).count()
        lunch_meals = MealRecord.objects.filter(
            student__batch=batch, meal_type__code="LUNCH"
        ).count()
        dinner_meals = MealRecord.objects.filter(
            student__batch=batch, meal_type__code="DINNER"
        ).count()
        return Response(
            {
                "batch_id": batch.id,
                "batch_name": batch.name,
                "total_students": batch.students.count(),
                "active_students": batch.students.filter(dining_active=True).count(),
                "total_confirmed_meals": total_meals,
                "lunch_meals": lunch_meals,
                "dinner_meals": dinner_meals,
            }
        )


class StudentViewSet(viewsets.ModelViewSet):
    search_fields = ("student_id", "user__full_name", "user__email", "room_number")
    filterset_fields = ("batch", "dining_active")
    ordering_fields = ("student_id", "created_at", "joined_date")

    def get_permissions(self):
        if self.action in ("list", "retrieve", "history"):
            return [IsAnyAdminStaff()]
        if self.action == "destroy":
            return [IsSuperAdmin()]
        return [IsDiningManager()]

    def get_queryset(self):
        return Student.objects.select_related("user", "batch").all()

    def get_serializer_class(self):
        if self.action in ("create", "update", "partial_update"):
            return StudentCreateUpdateSerializer
        return StudentListSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        student = serializer.save()
        log_audit_event(
            actor=request.user,
            action="CREATE_STUDENT",
            target_table="students",
            target_id=student.pk,
            new_values={
                "student_id": student.student_id,
                "full_name": student.user.full_name,
                "batch_id": student.batch_id,
            },
            request=request,
        )
        return Response(
            StudentListSerializer(student).data, status=status.HTTP_201_CREATED
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        prev = {
            "student_id": instance.student_id,
            "dining_active": instance.dining_active,
            "batch_id": instance.batch_id,
        }
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        student = serializer.save()
        log_audit_event(
            actor=request.user,
            action="UPDATE_STUDENT",
            target_table="students",
            target_id=student.pk,
            previous_values=prev,
            new_values={
                "student_id": student.student_id,
                "dining_active": student.dining_active,
                "batch_id": student.batch_id,
            },
            request=request,
        )
        return Response(StudentListSerializer(student).data)

    @action(detail=True, methods=["post"], url_path="toggle-dining")
    def toggle_dining(self, request, pk=None):
        student = self.get_object()
        prev_state = student.dining_active
        student.dining_active = not prev_state
        student.save(update_fields=["dining_active", "updated_at"])
        log_audit_event(
            actor=request.user,
            action="TOGGLE_STUDENT_DINING_ACCESS",
            target_table="students",
            target_id=student.pk,
            previous_values={"dining_active": prev_state},
            new_values={"dining_active": student.dining_active},
            request=request,
        )
        return Response(StudentListSerializer(student).data)

    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        """Returns individual student meal history & financial ledger summary for admins."""
        student = self.get_object()
        records = (
            MealRecord.objects.filter(student=student)
            .select_related("meal_type", "verified_by")
            .order_by("-meal_date", "-verified_at")[:100]
        )
        financial = get_student_financial_summary(student)
        return Response(
            {
                "student": StudentListSerializer(student).data,
                "financial_summary": financial,
                "recent_meals": [
                    {
                        "id": r.id,
                        "meal_date": str(r.meal_date),
                        "meal_type": r.meal_type.name,
                        "meal_type_code": r.meal_type.code,
                        "verification_method": r.verification_method,
                        "verified_at": r.verified_at,
                        "verified_by": r.verified_by.full_name,
                        "manual_reason": r.manual_reason,
                    }
                    for r in records
                ],
            }
        )

    def destroy(self, request, *args, **kwargs):
        # Soft-deactivate instead of hard deleting to protect meal & financial history
        student = self.get_object()
        student.dining_active = False
        student.save(update_fields=["dining_active", "updated_at"])
        log_audit_event(
            actor=request.user,
            action="DEACTIVATE_STUDENT",
            target_table="students",
            target_id=student.pk,
            new_values={"dining_active": False},
            request=request,
        )
        return Response({"detail": "Student dining access deactivated."})
