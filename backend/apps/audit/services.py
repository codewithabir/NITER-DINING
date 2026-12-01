from .models import AuditLog


def client_ip(request):
    if not request:
        return None
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_action(request, action, model_name, object_id="", old=None, new=None):
    """Write an audit entry. Never let audit failure break the business action."""
    try:
        AuditLog.objects.create(
            user=request.user if request and request.user.is_authenticated else None,
            action=action,
            model_name=model_name,
            object_id=str(object_id or ""),
            old_values=old or {},
            new_values=new or {},
            ip_address=client_ip(request),
        )
    except Exception:  # pragma: no cover - audit must not mask the real response
        import logging

        logging.getLogger(__name__).exception("Failed to write audit log")
