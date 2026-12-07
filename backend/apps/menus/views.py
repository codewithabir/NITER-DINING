from datetime import timedelta

from django.utils import timezone
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.audit.services import log_audit_event
from apps.core.permissions import IsAnyAdminStaff, IsDiningManager, IsStudent

from .models import MealType, Menu
from .serializers import MealTypeSerializer, MenuSerializer


class MealTypeListView(generics.ListAPIView):
    queryset = MealType.objects.filter(is_active=True)
    serializer_class = MealTypeSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None


class MenuAdminViewSet(viewsets.ModelViewSet):
    """Admin/Manager menu management. Unpublished menus can be deleted; published menus cannot."""

    serializer_class = MenuSerializer
    filterset_fields = ("meal_date", "meal_type", "is_published")
    search_fields = ("title", "notes", "items__item_name")

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsAnyAdminStaff()]
        return [IsDiningManager()]

    def get_queryset(self):
        return (
            Menu.objects.select_related("meal_type", "created_by")
            .prefetch_related("items")
            .all()
        )

    def perform_create(self, serializer):
        menu = serializer.save(created_by=self.request.user)
        log_audit_event(
            actor=self.request.user,
            action="CREATE_MENU",
            target_table="menus",
            target_id=menu.pk,
            new_values={
                "meal_date": str(menu.meal_date),
                "meal_type": menu.meal_type.code,
                "is_published": menu.is_published,
            },
            request=self.request,
        )

    @action(detail=True, methods=["post"])
    def publish(self, request, pk=None):
        menu = self.get_object()
        menu.is_published = True
        menu.save(update_fields=["is_published", "updated_at"])
        log_audit_event(
            actor=request.user,
            action="PUBLISH_MENU",
            target_table="menus",
            target_id=menu.pk,
            new_values={"is_published": True},
            request=request,
        )
        return Response(MenuSerializer(menu).data)

    def destroy(self, request, *args, **kwargs):
        menu = self.get_object()
        if menu.is_published:
            return Response(
                {"detail": "Published menus cannot be deleted. Edit the menu instead."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        menu_id = menu.pk
        menu.delete()
        log_audit_event(
            actor=request.user,
            action="DELETE_UNPUBLISHED_MENU",
            target_table="menus",
            target_id=menu_id,
            request=request,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class StudentMenuView(generics.ListAPIView):
    """Student view of today's, tomorrow's, and upcoming published menus."""

    serializer_class = MenuSerializer
    permission_classes = [IsStudent]
    pagination_class = None

    def get_queryset(self):
        today = timezone.localdate()
        start_date = self.request.query_params.get("start_date") or today
        end_date = self.request.query_params.get("end_date") or (today + timedelta(days=7))
        return (
            Menu.objects.filter(
                is_published=True,
                meal_date__gte=start_date,
                meal_date__lte=end_date,
            )
            .select_related("meal_type", "created_by")
            .prefetch_related("items")
            .order_by("meal_date", "meal_type_id")
        )
