"""
Custom middleware for DreamFast Django
"""

import logging
import time

from django.http import JsonResponse
from django.utils import timezone
from django.utils.deprecation import MiddlewareMixin

from api.models import APILog

logger = logging.getLogger(__name__)


class APILoggingMiddleware(MiddlewareMixin):
    """Middleware to log API requests"""

    def process_request(self, request):
        """Store request start time"""
        request._api_start_time = time.time()

    def process_response(self, request, response):
        """Log API request and response"""
        if hasattr(request, "_api_start_time"):
            response_time = (
                time.time() - request._api_start_time
            ) * 1000  # Convert to milliseconds

            # Only log API requests (not static files, admin, etc.)
            if request.path.startswith("/api/"):
                try:
                    # Get user and API key
                    user = getattr(request, "user", None)
                    api_key = None

                    # Extract API key from headers
                    api_key_header = request.META.get(
                        "HTTP_X_API_KEY"
                    ) or request.META.get("HTTP_AUTHORIZATION")
                    if api_key_header and api_key_header.startswith("Bearer "):
                        api_key_value = api_key_header[7:]
                        try:
                            from api.models import APIKey

                            api_key = APIKey.objects.get(key=api_key_value)
                        except APIKey.DoesNotExist:
                            pass

                    # Log the request
                    APILog.objects.create(
                        user=user if user and user.is_authenticated else None,
                        api_key=api_key,
                        method=request.method,
                        endpoint=request.path,
                        request_data=self._extract_request_data(request),
                        status_code=response.status_code,
                        response_data=self._extract_response_data(response),
                        response_time_ms=response_time,
                        ip_address=self._get_client_ip(request),
                        user_agent=request.META.get("HTTP_USER_AGENT", ""),
                    )

                except Exception as e:
                    logger.error(f"Failed to log API request: {e}")

        return response

    def _extract_request_data(self, request):
        """Extract request data for logging"""
        try:
            if request.method in ["POST", "PUT", "PATCH"]:
                if request.content_type == "application/json":
                    import json

                    return json.loads(request.body.decode("utf-8"))
                else:
                    return dict(request.POST)
            return {}
        except Exception:
            return {}

    def _extract_response_data(self, response):
        """Extract response data for logging"""
        try:
            if hasattr(response, "content") and response.content:
                if response.get("Content-Type", "").startswith("application/json"):
                    import json

                    return json.loads(response.content.decode("utf-8"))
            return {}
        except Exception:
            return {}

    def _get_client_ip(self, request):
        """Get client IP address"""
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            ip = x_forwarded_for.split(",")[0]
        else:
            ip = request.META.get("REMOTE_ADDR")
        return ip


class RateLimitMiddleware(MiddlewareMixin):
    """Middleware for rate limiting"""

    def process_request(self, request):
        """Check rate limits"""
        if request.path.startswith("/api/"):
            # Skip rate limiting for health checks
            if request.path == "/api/health/":
                return None

            # Get API key
            api_key_header = request.META.get("HTTP_X_API_KEY") or request.META.get(
                "HTTP_AUTHORIZATION"
            )
            if api_key_header and api_key_header.startswith("Bearer "):
                api_key_value = api_key_header[7:]
                try:
                    from api.models import APIKey

                    api_key = APIKey.objects.get(key=api_key_value, is_active=True)

                    # Check rate limits (simplified implementation)
                    # In production, use Redis or similar for proper rate limiting
                    from django.core.cache import cache

                    # Hourly rate limit
                    hourly_key = f"rate_limit_hourly_{api_key.id}"
                    hourly_requests = cache.get(hourly_key, 0)
                    if hourly_requests >= api_key.requests_per_hour:
                        return JsonResponse(
                            {
                                "error": "Hourly rate limit exceeded",
                                "limit": api_key.requests_per_hour,
                            },
                            status=429,
                        )

                    # Daily rate limit
                    daily_key = f"rate_limit_daily_{api_key.id}"
                    daily_requests = cache.get(daily_key, 0)
                    if daily_requests >= api_key.requests_per_day:
                        return JsonResponse(
                            {
                                "error": "Daily rate limit exceeded",
                                "limit": api_key.requests_per_day,
                            },
                            status=429,
                        )

                    # Increment counters
                    cache.set(hourly_key, hourly_requests + 1, 3600)  # 1 hour
                    cache.set(daily_key, daily_requests + 1, 86400)  # 1 day

                except APIKey.DoesNotExist:
                    pass

        return None
