class ContentSecurityPolicyMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; base-uri 'self'; object-src 'none'; frame-ancestors 'self'; "
            "img-src 'self' data: https://maps.gstatic.com https://*.google.com https://*.googleapis.com; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' data: https://fonts.gstatic.com; "
            "script-src 'self' 'unsafe-inline' https://www.youtube.com https://www.google.com https://*.googleapis.com; "
            "frame-src 'self' https://www.youtube.com https://www.google.com https://maps.google.com https://maps.gstatic.com; "
            "connect-src 'self' https://www.google.com https://*.googleapis.com; form-action 'self'"
        )
        return response
