"""
Helper service for recording tamper-evident audit entries.
"""
from typing import Any

from .models import AuditLog


def get_client_ip(request) -> str | None:
    if request is None:
        return None
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_audit_event(
    *,
    actor,
    action: str,
    target_table: str,
    target_id: Any = "",
    previous_values: dict | None = None,
    new_values: dict | None = None,
    request=None,
) -> AuditLog:
    return AuditLog.objects.create(
        actor=actor if (actor and getattr(actor, "is_authenticated", False)) else None,
        action=action,
        target_table=target_table,
        target_id=str(target_id) if target_id is not None else "",
        previous_values=previous_values,
        new_values=new_values,
        ip_address=get_client_ip(request),
    )
