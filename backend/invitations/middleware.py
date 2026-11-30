class PermissionsPolicyMiddleware:
    """Autorise la caméra uniquement pour notre propre origine (page /scan)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response.headers.setdefault(
            "Permissions-Policy",
            "camera=(self), microphone=(), geolocation=(), payment=(), usb=()",
        )
        return response
