from django.conf import settings
from django.http import JsonResponse

from .current_user import set_actor


class InternalAPIMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith("/api/public/"):
            actor_code = request.headers.get("X-Employee-Code", "")
            if actor_code:
                set_actor(actor_code)
            return self.get_response(request)

        if request.path.startswith("/api/internal/"):
            api_key = request.headers.get("X-Internal-API-Key")
            if not api_key or api_key != settings.INTERNAL_API_KEY:
                return JsonResponse(
                    {"detail": "Unauthorized — invalid or missing internal API key."},
                    status=401,
                )

            actor_code = request.headers.get("X-Actor-Employee-Code", "")
            if actor_code:
                set_actor(actor_code)

        return self.get_response(request)
