"""Views for login and registration."""
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import GenericAPIView
from rest_framework.throttling import ScopedRateThrottle

from core.authentication import SessionOrTokenAuthentication
from auth_app.api.serializers import LoginSerializer, RegistrationSerializer


def build_auth_payload(user):
    """Return the token and identity the frontend stores after login or registration."""
    token, _ = Token.objects.get_or_create(user=user)
    return {'token': token.key, 'user_id': user.pk, 'username': user.username, 'email': user.email}

class LoginView(GenericAPIView):
    serializer_class = LoginSerializer
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'login'

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        return Response(
            build_auth_payload(serializer.validated_data['user'])
        )

class RegistrationView(APIView):
    """Creates a business or customer account and returns its token."""

    authentication_classes = [SessionOrTokenAuthentication]
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'registration'

    def get(self, request):
        """Display registration form for browsable API."""
        return Response({
            'detail': 'POST your registration data (username, email, password, repeated_password, type) to this endpoint.'
        })

    def post(self, request):
        """Create the account and return its token with status 201."""
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(build_auth_payload(user), status=status.HTTP_201_CREATED)


