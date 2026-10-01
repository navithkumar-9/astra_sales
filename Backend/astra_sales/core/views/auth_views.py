from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from core.services.auth_service import AuthService
from core.response import success_response, error_response

class LoginView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request):
        username = request.data.get("username") or request.data.get("user_name")
        password = request.data.get("password")
        
        if not username or not password:
            return error_response(message="Username and password required.", status_code=status.HTTP_400_BAD_REQUEST)
            
        data, error = AuthService.login(username, password)
        if error:
            return error_response(message=error, status_code=status.HTTP_401_UNAUTHORIZED)
            
        return success_response(
            data={
                "role": data["user"]["role"],
                "tokens": {
                    "access": data["access"],
                    "refresh": data["refresh"]
                },
                "user": data["user"]
            },
            message="Login successful."
        )


class LogoutView(APIView):
    def post(self, request):
        try:
            from rest_framework_simplejwt.tokens import RefreshToken
            refresh_token = request.data.get("refresh")
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
            return success_response(message="Logged out successfully.")
        except Exception:
            # Degrade gracefully if token already invalid/expired
            return success_response(message="Logged out successfully.")
