class ContentSecurityPolicyMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response.setdefault("Content-Security-Policy", (
            "default-src 'self'; base-uri 'none'; object-src 'none'; frame-ancestors 'none'; "
            "img-src 'self' data:; style-src 'self' 'unsafe-inline'; font-src 'self'; "
            "script-src 'self'; frame-src https://maps.google.com https://www.google.com; "
            "form-action 'self'"
        ))
        response.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        return response
