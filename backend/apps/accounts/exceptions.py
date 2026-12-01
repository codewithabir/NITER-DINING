from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    """Keep DRF's validation errors but ensure every error has a readable message."""
    response = exception_handler(exc, context)
    if response is not None and isinstance(response.data, dict):
        if "detail" not in response.data and "non_field_errors" in response.data:
            errors = response.data["non_field_errors"]
            if isinstance(errors, list) and errors:
                response.data["detail"] = str(errors[0])
    return response
