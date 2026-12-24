"""Entrada e saída dos endpoints de autenticação (PRD §11.2)."""

from typing import Any

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.files.base import File
from django.urls import reverse
from rest_framework import serializers

from accounts.models import EMAIL_TAKEN_MESSAGE, User
from base import files

CONSENT_MESSAGE = "Aceite a política de privacidade para criar a conta."
CONTINUE_CONSENT_MESSAGE = "Aceite a política de privacidade para continuar."
MISMATCH_MESSAGE = "As senhas não conferem."


def email_is_taken(email: str) -> bool:
    """Diz se já há conta com o e-mail, sem diferenciar maiúsculas."""
    return User.objects.filter(email__iexact=email).exists()


def avatar_url(user: User) -> str | None:
    """Endereço protegido da foto do próprio usuário, ou ``None`` sem foto.

    O ``v`` é o nome aleatório do arquivo: muda a cada foto, para o navegador não
    continuar mostrando a anterior.
    """
    name = user.avatar.name
    if not name:
        return None
    version = name.rsplit("/", 1)[-1].partition(".")[0]
    return f"{reverse('me-avatar')}?v={version}"


def _password_field() -> serializers.CharField:
    # Espaços fazem parte da senha: o padrão do DRF os removeria.
    return serializers.CharField(write_only=True, trim_whitespace=False)


class SessionUserSerializer(serializers.ModelSerializer[User]):
    """Dados do usuário da sessão."""

    onboarding_completed = serializers.SerializerMethodField()
    avatar_url = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("code", "full_name", "email", "onboarding_completed", "theme", "avatar_url")
        read_only_fields = ("code", "full_name", "email", "theme")

    def get_avatar_url(self, user: User) -> str | None:
        """Foto, se houver."""
        return avatar_url(user)

    def get_onboarding_completed(self, user: User) -> bool:
        """Se a escolha de seções já foi feita."""
        return user.onboarding_completed_at is not None


class SessionSerializer(serializers.Serializer[Any]):
    """Estado da sessão. Sem login, ``user`` é nulo."""

    user = SessionUserSerializer(read_only=True, allow_null=True)
    consent_required = serializers.BooleanField(read_only=True)
    has_password = serializers.BooleanField(read_only=True)
    reauth_recent = serializers.BooleanField(read_only=True)
    show_code = serializers.BooleanField(read_only=True)
    build_version = serializers.CharField(read_only=True)


class SignupSerializer(serializers.Serializer[Any]):
    """Cadastro local (RF01.1)."""

    full_name = serializers.CharField(max_length=150)
    email = serializers.EmailField(max_length=254)
    password = _password_field()
    password_confirm = _password_field()
    accept_privacy = serializers.BooleanField(
        write_only=True, error_messages={"required": CONSENT_MESSAGE}
    )

    def validate_email(self, value: str) -> str:
        """E-mail único."""
        if email_is_taken(value):
            raise serializers.ValidationError(EMAIL_TAKEN_MESSAGE)
        return value

    def validate_accept_privacy(self, value: bool) -> bool:
        """O aceite é obrigatório (RF17.1)."""
        if not value:
            raise serializers.ValidationError(CONSENT_MESSAGE)
        return value

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        """Confirmação e validadores nativos de senha."""
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError({"password_confirm": [MISMATCH_MESSAGE]})
        candidate = User(email=attrs["email"], full_name=attrs["full_name"])
        try:
            validate_password(attrs["password"], candidate)
        except DjangoValidationError as error:
            raise serializers.ValidationError({"password": error.messages}) from error
        return attrs


class LoginSerializer(serializers.Serializer[Any]):
    """Código SIGP e senha (D-03)."""

    username = serializers.CharField(label="Usuário", max_length=254)
    password = _password_field()


class ReauthSerializer(serializers.Serializer[Any]):
    """Senha atual de quem já está logado."""

    password = _password_field()


class ConsentSerializer(serializers.Serializer[Any]):
    """Aceite da política depois do primeiro login pelo Google (RF17.1)."""

    accept_privacy = serializers.BooleanField(
        write_only=True, error_messages={"required": CONTINUE_CONSENT_MESSAGE}
    )

    def validate_accept_privacy(self, value: bool) -> bool:
        """O aceite é obrigatório."""
        if not value:
            raise serializers.ValidationError(CONTINUE_CONSENT_MESSAGE)
        return value


class PasswordSetSerializer(serializers.Serializer[Any]):
    """A primeira senha de uma conta do Google."""

    new_password = _password_field()
    new_password_confirm = _password_field()


class PasswordResetSerializer(serializers.Serializer[Any]):
    """Código SIGP ou e-mail."""

    identifier = serializers.CharField(max_length=254)


class PasswordResetConfirmSerializer(serializers.Serializer[Any]):
    """Link recebido e a senha nova."""

    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = _password_field()
    new_password_confirm = _password_field()


class ProfileSerializer(serializers.ModelSerializer[User]):
    """O perfil da conta. O código não muda (RF02.4)."""

    avatar_url = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("code", "full_name", "email", "theme", "avatar_url")
        read_only_fields = ("code", "full_name", "email", "theme")

    def get_avatar_url(self, user: User) -> str | None:
        """Foto, se houver."""
        return avatar_url(user)


class ProfileUpdateSerializer(serializers.Serializer[Any]):
    """Nome, e-mail e tema (RF05.1, RF04.3). Outros campos, como ``code``, são ignorados."""

    full_name = serializers.CharField(max_length=150, required=False)
    theme = serializers.ChoiceField(choices=User.Theme.choices, required=False)
    email = serializers.EmailField(max_length=254, required=False)
    current_password = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=True,
        trim_whitespace=False,
        help_text="Exigida para trocar o e-mail de uma conta com senha.",
    )


class AvatarUploadSerializer(serializers.Serializer[Any]):
    """A foto nova (multipart). O ``content_type`` enviado é ignorado."""

    # O tipo e o tamanho são conferidos por ``base.files``, pelo conteúdo real.
    avatar = serializers.FileField(
        write_only=True,
        allow_empty_file=True,
        help_text="JPEG, PNG ou WebP de até 2 MB.",
    )

    def validate_avatar(self, value: File[Any]) -> File[Any]:
        """Confere o arquivo e devolve a versão regravada, sem metadados."""
        files.validate_upload(value, files.AVATAR)
        return files.reencode_image(value)


class PasswordChangeSerializer(serializers.Serializer[Any]):
    """Senha atual e a nova, que precisa ser diferente (RF05.4)."""

    current_password = _password_field()
    new_password = _password_field()
    new_password_confirm = _password_field()


class DetailSerializer(serializers.Serializer[Any]):
    """Mensagem para a pessoa."""

    detail = serializers.CharField(read_only=True)
