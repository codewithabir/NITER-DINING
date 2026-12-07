from django.db import transaction
from rest_framework import serializers

from .models import MealType, Menu, MenuItem


class MealTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = MealType
        fields = (
            "id",
            "code",
            "name",
            "request_cutoff_time",
            "service_start_time",
            "service_end_time",
            "is_active",
        )


class MenuItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = MenuItem
        fields = ("id", "item_name", "description", "sort_order")


class MenuSerializer(serializers.ModelSerializer):
    meal_type_code = serializers.CharField(source="meal_type.code", read_only=True)
    meal_type_name = serializers.CharField(source="meal_type.name", read_only=True)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True)
    items = MenuItemSerializer(many=True)

    class Meta:
        model = Menu
        fields = (
            "id",
            "meal_date",
            "meal_type",
            "meal_type_code",
            "meal_type_name",
            "title",
            "notes",
            "is_published",
            "created_by",
            "created_by_name",
            "items",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_by", "created_by_name", "created_at", "updated_at")

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError("A menu must contain at least one food item.")
        return value

    @transaction.atomic
    def create(self, validated_data):
        items_data = validated_data.pop("items", [])
        menu = Menu.objects.create(**validated_data)
        MenuItem.objects.bulk_create(
            [
                MenuItem(
                    menu=menu,
                    item_name=item["item_name"],
                    description=item.get("description", ""),
                    sort_order=item.get("sort_order", idx),
                )
                for idx, item in enumerate(items_data)
            ]
        )
        return menu

    @transaction.atomic
    def update(self, instance, validated_data):
        items_data = validated_data.pop("items", None)
        for attr, val in validated_data.items():
            setattr(instance, attr, val)
        instance.save()

        if items_data is not None:
            instance.items.all().delete()
            MenuItem.objects.bulk_create(
                [
                    MenuItem(
                        menu=instance,
                        item_name=item["item_name"],
                        description=item.get("description", ""),
                        sort_order=item.get("sort_order", idx),
                    )
                    for idx, item in enumerate(items_data)
                ]
            )
        return instance
