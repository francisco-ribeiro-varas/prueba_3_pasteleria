from django.conf import settings


class AdminSessionIsolationMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.session_cookie_name = settings.SESSION_COOKIE_NAME
        self.admin_session_cookie_name = settings.ADMIN_SESSION_COOKIE_NAME
        self.admin_session_cookie_path = settings.ADMIN_SESSION_COOKIE_PATH

    def __call__(self, request):
        is_admin_request = request.path == '/admin' or request.path.startswith('/admin/')
        if is_admin_request:
            admin_session = request.COOKIES.pop(self.admin_session_cookie_name, None)
            request.COOKIES.pop(self.session_cookie_name, None)
            if admin_session is not None:
                request.COOKIES[self.session_cookie_name] = admin_session

        response = self.get_response(request)

        if is_admin_request:
            session_cookie = response.cookies.pop(self.session_cookie_name, None)
            if session_cookie is not None:
                response.set_cookie(
                    self.admin_session_cookie_name,
                    session_cookie.value,
                    max_age=session_cookie['max-age'] or None,
                    expires=session_cookie['expires'] or None,
                    path=self.admin_session_cookie_path,
                    domain=session_cookie['domain'] or None,
                    secure=bool(session_cookie['secure']),
                    httponly=bool(session_cookie['httponly']),
                    samesite=session_cookie['samesite'] or None,
                )

        return response
