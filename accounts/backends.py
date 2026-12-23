"""Login local pelo código SIGP (D-03, PRD §15.1)."""

from typing import Any

from allauth.account.auth_backends import AuthenticationBackend
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.base_user import AbstractBaseUser
from django.http import HttpRequest

from accounts.models import User


def normalize_code(value: str) -> str:
    """Forma canônica do código digitado: sem espaços nas pontas, em maiúsculas."""
    return value.strip().upper()


class CodeBackend(ModelBackend):
    """Autentica por código SIGP e senha. O e-mail não é aceito.

    Todo caminho que falha roda o hasher uma vez, para o tempo de resposta não
    revelar se a conta existe ou se tem senha: aqui quando o código não existe,
    e dentro de ``check_password`` quando a senha é inutilizável.
    """

    def authenticate(
        self,
        request: HttpRequest | None,
        username: str | None = None,
        password: str | None = None,
        **kwargs: Any,
    ) -> User | None:
        """``username`` é o nome usado pelo formulário do admin; a API manda ``code``."""
        code = username or kwargs.get(User.USERNAME_FIELD)
        if code is None or password is None:
            return None
        try:
            user = User.objects.get(code=normalize_code(code))
        except User.DoesNotExist:
            User().set_password(password)
            return None
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None


class AllauthBackend(AuthenticationBackend):
    """Backend do allauth sem login por senha.

    O allauth o usa para abrir a sessão de quem entra pelo Google. Como veio,
    aceitaria e-mail e senha em qualquer ``authenticate`` (inclusive o do admin),
    contra a D-03.
    """

    def authenticate(
        self, request: HttpRequest | None, **credentials: Any
    ) -> AbstractBaseUser | None:
        """Nunca autentica: senha é só com o :class:`CodeBackend`."""
        return None
