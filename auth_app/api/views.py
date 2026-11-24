"""Views for login and registration."""
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from auth_app.api.serializers import LoginSerializer, RegistrationSerializer


def build_auth_payload(user):
    """Return the token and identity the frontend stores after login or registration."""
    token, _ = Token.objects.get_or_create(user=user)
    return {'token': token.key, 'user_id': user.pk, 'username': user.username, 'email': user.email}


class LoginView(APIView):
    """Exchanges valid credentials for an API token."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        """Return the token for valid credentials, otherwise 400."""
        serializer = LoginSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        return Response(build_auth_payload(serializer.validated_data['user']), status=status.HTTP_200_OK)


class RegistrationView(APIView):
    """Creates a business or customer account and returns its token."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        """Create the account and return its token with status 201."""
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(build_auth_payload(user), status=status.HTTP_201_CREATED)
