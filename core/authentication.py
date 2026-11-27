"""Custom authentication classes that support both SessionAuthentication and TokenAuthentication."""
from rest_framework.authentication import TokenAuthentication, SessionAuthentication
from rest_framework.exceptions import AuthenticationFailed


class SessionOrTokenAuthentication(TokenAuthentication, SessionAuthentication):
    """
    Try TokenAuthentication first; fall back to SessionAuthentication for browsable API.
    This allows the browsable API login to work while keeping Token-only for API clients.
    """

    def authenticate(self, request):
        """Authenticate using token if available, otherwise try session."""
        try:
            return TokenAuthentication().authenticate(request)
        except (AuthenticationFailed, TypeError):
            try:
                return SessionAuthentication().authenticate(request)
            except (AuthenticationFailed, TypeError):
                return None
