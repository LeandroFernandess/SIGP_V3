"""Configurações do SIGP.

Um único módulo para todos os ambientes. Os valores vêm do ambiente ou do
arquivo ``.env``; ``NOME_FILE`` (Docker secret) tem prioridade sobre ``NOME``.
"""

import re
from pathlib import Path

import environ
from django.core.exceptions import ImproperlyConfigured
from django.utils.csp import CSP

from core.env import database_url, env_bool, env_int, env_list, env_value

BASE_DIR = Path(__file__).resolve().parent.parent

# Não sobrescreve variáveis já definidas no ambiente.
if (BASE_DIR / ".env").is_file():
    environ.Env.read_env(BASE_DIR / ".env")

DEBUG = env_bool("DEBUG", False)

SECRET_KEY = env_value("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    raise ImproperlyConfigured("Defina DJANGO_SECRET_KEY (ou DJANGO_SECRET_KEY_FILE).")

ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")

INSTALLED_APPS = [
    "django.contrib.admin",
    # "accounts" precisa vir antes de "django.contrib.auth" para substituir o
    # comando createsuperuser.
    "accounts",
    "base",
    "sections",
    "dashboard",
    "todos",
    "shopping",
    "income",
    "bookmarks",
    "wishlist",
    "reminders",
    "documents",
    "finances",
    "health",
    "ai",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    # django-allauth só para o Google, no modo headless (PRD §15.2, D-04).
    "allauth",
    "allauth.account",
    "allauth.socialaccount",
    "allauth.socialaccount.providers.google",
    "allauth.headless",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.csp.ContentSecurityPolicyMiddleware",
    # Antes de quem lê o corpo (o CSRF, por exemplo).
    "base.middleware.RequestSizeLimitMiddleware",
    # Das rotas do allauth, só as que a SPA usa respondem.
    "accounts.middleware.AllauthSurfaceMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    # Desvincular o Google exige a senha atual confirmada há pouco (RF01.5b).
    "accounts.middleware.ReauthGuardMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "allauth.account.middleware.AccountMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "core.urls"
WSGI_APPLICATION = "core.wsgi.application"
ASGI_APPLICATION = "core.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# Banco de dados: somente PostgreSQL (a sequence do código SIGP depende dele).
_database_url = database_url()
if not _database_url.startswith(("postgres://", "postgresql://")):
    raise ImproperlyConfigured("Defina DATABASE_URL apontando para um PostgreSQL.")
DATABASES = {"default": environ.Env.db_url_config(_database_url)}
# O E2E sobe um `testserver` com banco próprio, para não disputar o dos testes unitários.
if _test_database := env_value("TEST_DATABASE_NAME"):
    DATABASES["default"]["TEST"] = {"NAME": _test_database}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Cache no banco: os contadores do limite de tentativas valem entre réplicas (RF01.4).
# A tabela é criada pelo migrate_with_lock (createcachetable).
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "sigp_cache",
        # Com o padrão (300), uma enxurrada de chaves apagaria bloqueios ativos.
        "OPTIONS": {"MAX_ENTRIES": 100_000},
    }
}

# Autenticação
AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = [
    "accounts.backends.CodeBackend",
    # Sessões abertas pelo allauth (login com Google); não aceita senha.
    "accounts.backends.AllauthBackend",
]
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
        # O padrão usa username, first_name e last_name, que o User não tem.
        "OPTIONS": {"user_attributes": ("code", "full_name", "email")},
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Localização (RNF06)
LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_I18N = True
USE_TZ = True

# Arquivos estáticos e build da SPA
FRONTEND_DIST_DIR = BASE_DIR / "frontend" / "dist"
SPA_INDEX_PATH = FRONTEND_DIST_DIR / "index.html"
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [FRONTEND_DIST_DIR] if FRONTEND_DIST_DIR.is_dir() else []
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if DEBUG
            else "whitenoise.storage.CompressedManifestStaticFilesStorage"
        )
    },
}

_VITE_HASHED_ASSET = re.compile(r"^/static/assets/.+-[A-Za-z0-9_-]{8}\.\w+$")
_DJANGO_HASHED_ASSET = re.compile(r"^/static/.+\.[0-9a-f]{12}\.\w+$")


def WHITENOISE_IMMUTABLE_FILE_TEST(path: str, url: str) -> bool:
    """Marca como imutáveis os assets com hash do Vite e do Django (RNF08)."""
    return bool(_VITE_HASHED_ASSET.match(url) or _DJANGO_HASHED_ASSET.match(url))


# Sem collectstatic (dev e testes) a pasta não existe; o modo autorefresh evita
# a varredura inicial e o aviso "No directory at".
WHITENOISE_AUTOREFRESH = not STATIC_ROOT.is_dir()

# Mídia privada: não há MEDIA_URL público (PRD §15.4).
MEDIA_ROOT = env_value("MEDIA_ROOT", str(BASE_DIR / "media"))

# Envelope de um envio (PRD §15.4), o mesmo do Traefik em produção: cabe um documento
# de 10 MB com a moldura do multipart. O limite de cada tipo fica em base/files.py.
# As duas opções do Django não barram arquivos; quem barra é o middleware.
UPLOAD_MAX_REQUEST_BYTES = 12 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = UPLOAD_MAX_REQUEST_BYTES
FILE_UPLOAD_MAX_MEMORY_SIZE = UPLOAD_MAX_REQUEST_BYTES

ADMIN_URL = env_value("ADMIN_URL", "admin/").strip("/") + "/"

# E-mail
EMAIL_BACKEND = env_value("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = env_value("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = env_int("EMAIL_PORT", 587)
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
EMAIL_HOST_USER = env_value("EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = env_value("EMAIL_HOST_PASSWORD")
DEFAULT_FROM_EMAIL = env_value("DEFAULT_FROM_EMAIL", "SIGP <no-reply@localhost>")
# Só para o backend em arquivo, usado em desenvolvimento e no E2E.
EMAIL_FILE_PATH = env_value("EMAIL_FILE_PATH", str(BASE_DIR / ".mail"))
if not DEBUG and EMAIL_BACKEND.endswith("filebased.EmailBackend"):
    raise ImproperlyConfigured(
        "O e-mail em arquivo é só para desenvolvimento (DEBUG=True): "
        "ele grava links de redefinição de senha em disco."
    )

FRONTEND_BASE_URL = env_value("FRONTEND_BASE_URL", "http://localhost:5173")
PRIVACY_POLICY_VERSION = env_value("PRIVACY_POLICY_VERSION", "2026-12")
# Versão do build, informada por session/ (a imagem a recebe como build-arg).
BUILD_VERSION = env_value("BUILD_VERSION", "dev")

# Google (PRD RF01.5 e §15.2). O django-allauth entra só para isto, no modo headless.
GOOGLE_OAUTH_CLIENT_ID = env_value("GOOGLE_OAUTH_CLIENT_ID")
GOOGLE_OAUTH_CLIENT_SECRET = env_value("GOOGLE_OAUTH_CLIENT_SECRET")
# Troca o lado externo do Google por um falso, sem rede. Só para testes e E2E: quem
# controla o navegador escolhe quem "o Google" diz que é.
GOOGLE_OAUTH_SIMULATED = env_bool("GOOGLE_OAUTH_SIMULATED", False)
if GOOGLE_OAUTH_SIMULATED and not DEBUG:
    raise ImproperlyConfigured(
        "GOOGLE_OAUTH_SIMULATED é só para desenvolvimento e testes (DEBUG=True): "
        "ligado, qualquer pessoa entraria como quem quisesse."
    )

# Finanças: Open Finance pelo Pluggy Passport (PRD RF24 e §15.11). Só o dono vê a seção; os
# três segredos ficam só no servidor e, sem eles, a seção responde 503.
PLUGGY_CLIENT_ID = env_value("PLUGGY_CLIENT_ID")
PLUGGY_CLIENT_SECRET = env_value("PLUGGY_CLIENT_SECRET")
PLUGGY_ITEM_ID = env_value("PLUGGY_ITEM_ID")
FINANCES_OWNER_CODE = env_value("FINANCES_OWNER_CODE", "SIGP01")
# Troca o lado externo da Pluggy por um simulador, sem rede. Só para testes e E2E: os
# dados são inventados.
PLUGGY_SIMULATED = env_bool("PLUGGY_SIMULATED", False)
if PLUGGY_SIMULATED and not DEBUG:
    raise ImproperlyConfigured(
        "PLUGGY_SIMULATED é só para desenvolvimento e testes (DEBUG=True): "
        "a seção Finanças mostraria dados inventados."
    )

# IA (PRD §15.10): o SIGP fala só com o servidor de API do Hermes. O dono usa o Hermes
# pessoal dele; os demais, um perfil no container do SIGP. As chaves dos modelos ficam no
# Hermes, nunca aqui.
AI_ENABLED = env_bool("AI_ENABLED", False)
HEALTH_AI_ENABLED = env_bool("HEALTH_AI_ENABLED", False)
HEALTH_AI_DAILY_LIMIT = env_int("HEALTH_AI_DAILY_LIMIT", 20)
HEALTH_AI_5H_LIMIT = env_int("HEALTH_AI_5H_LIMIT", 5)
HEALTH_AI_WEEKLY_LIMIT = env_int("HEALTH_AI_WEEKLY_LIMIT", 40)
AI_DAILY_MESSAGE_LIMIT = env_int("AI_DAILY_MESSAGE_LIMIT", 100)
AI_5H_MESSAGE_LIMIT = env_int("AI_5H_MESSAGE_LIMIT", 20)
AI_WEEKLY_MESSAGE_LIMIT = env_int("AI_WEEKLY_MESSAGE_LIMIT", 300)
AI_TIMEOUT_SECONDS = env_int("AI_TIMEOUT_SECONDS", 50)
#: O plano Go do autor é pessoal: a ToS do OpenCode proíbe servir terceiros com ele.
#: Desligado por padrão; os usuários só usam IA quando houver um provedor próprio (D-44).
HERMES_SHARED_GO_ENABLED = env_bool("HERMES_SHARED_GO_ENABLED", False)
HERMES_API_BASE_URL = env_value("HERMES_API_BASE_URL")
HERMES_API_KEY = env_value("HERMES_API_KEY")
HERMES_PROVISION_URL = env_value("HERMES_PROVISION_URL")
HERMES_PROVISION_KEY = env_value("HERMES_PROVISION_KEY")
HERMES_OWNER_API_BASE_URL = env_value("HERMES_OWNER_API_BASE_URL")
HERMES_OWNER_API_KEY = env_value("HERMES_OWNER_API_KEY")
# Troca o Hermes por um simulador, sem rede. Só para testes e E2E: os valores lidos dos
# laudos são inventados.
HERMES_SIMULATED = env_bool("HERMES_SIMULATED", False)
if HERMES_SIMULATED and not DEBUG:
    raise ImproperlyConfigured(
        "HERMES_SIMULATED é só para desenvolvimento e testes (DEBUG=True): "
        "a leitura de laudos devolveria valores inventados."
    )

SOCIALACCOUNT_PROVIDERS = {
    "google": {
        "APP": {"client_id": GOOGLE_OAUTH_CLIENT_ID, "secret": GOOGLE_OAUTH_CLIENT_SECRET},
        "SCOPE": ["profile", "email"],
        "AUTH_PARAMS": {"access_type": "online"},
        "OAUTH_PKCE_ENABLED": True,
        # Com True, o login social entraria na conta local de mesmo e-mail.
        "EMAIL_AUTHENTICATION": False,
        "provider_class": "accounts.providers.SigpGoogleProvider",
    }
}
SOCIALACCOUNT_ADAPTER = "accounts.adapters.SigpSocialAccountAdapter"
SOCIALACCOUNT_EMAIL_AUTHENTICATION = False
SOCIALACCOUNT_EMAIL_AUTHENTICATION_AUTO_CONNECT = False
SOCIALACCOUNT_AUTO_SIGNUP = True
SOCIALACCOUNT_QUERY_EMAIL = True
SOCIALACCOUNT_STORE_TOKENS = False
SOCIALACCOUNT_ONLY = False

ACCOUNT_ADAPTER = "accounts.adapters.SigpAccountAdapter"
ACCOUNT_USER_MODEL_USERNAME_FIELD = None
ACCOUNT_USER_MODEL_EMAIL_FIELD = "email"
# Exigidos pelos checks do allauth. Cadastro e login por senha são os do SIGP.
ACCOUNT_LOGIN_METHODS = {"email"}
ACCOUNT_SIGNUP_FIELDS = ["email*"]
# O Google já entrega o e-mail verificado: o allauth não envia e-mail nenhum.
ACCOUNT_EMAIL_VERIFICATION = "none"

HEADLESS_ONLY = True
HEADLESS_CLIENTS = ("browser",)
_SPA = FRONTEND_BASE_URL.rstrip("/")
HEADLESS_FRONTEND_URLS = {
    "socialaccount_login_error": f"{_SPA}/retorno-google",
    # Os demais pertencem a fluxos do allauth que o SIGP mantém fechados; sem eles,
    # o modo HEADLESS_ONLY levantaria ImproperlyConfigured se um dia fossem usados.
    "account_signup": f"{_SPA}/cadastro",
    "account_reset_password": f"{_SPA}/recuperar-senha",
    "account_reset_password_from_key": f"{_SPA}/recuperar-senha?key={{key}}",
    "account_confirm_email": f"{_SPA}/entrar?key={{key}}",
}

# Segurança HTTP (RNF07). Os padrões endurecem tudo quando DEBUG=False.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", not DEBUG)
SECURE_REDIRECT_EXEMPT = [r"^health/$"]  # healthcheck interno, sem TLS
SECURE_HSTS_SECONDS = env_int("SECURE_HSTS_SECONDS", 0 if DEBUG else 15_552_000)
SECURE_HSTS_INCLUDE_SUBDOMAINS = env_bool("SECURE_HSTS_INCLUDE_SUBDOMAINS", not DEBUG)
SECURE_HSTS_PRELOAD = env_bool("SECURE_HSTS_PRELOAD", not DEBUG)
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_AGE = env_int("SESSION_COOKIE_AGE", 1_209_600)
SESSION_SAVE_EVERY_REQUEST = True
# CSRF recusado fora do DRF (endpoints sem sessão) também sai no formato da API.
CSRF_FAILURE_VIEW = "base.views.csrf_failure"

# CSP (PRD §15.7): só relata na Sprint 1; passa a ser aplicada na Sprint 12.
SECURE_CSP_REPORT_ONLY = {
    "default-src": [CSP.SELF],
    "script-src": [CSP.SELF],
    "style-src": [CSP.SELF],
    "img-src": [CSP.SELF, "data:", "blob:"],
    "connect-src": [CSP.SELF],
    "font-src": [CSP.SELF],
    "frame-ancestors": [CSP.NONE],
    "form-action": [CSP.SELF, "https://accounts.google.com"],
    "base-uri": [CSP.SELF],
    "object-src": [CSP.NONE],
}

# Log técnico: o padrão do Django não mostra INFO de apps do projeto, e a exclusão de
# dados ao desativar uma seção precisa ficar registrada (RF03.5).
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {
        "sections": {"handlers": ["console"], "level": "INFO"},
        "base": {"handlers": ["console"], "level": "INFO"},
        "finances": {"handlers": ["console"], "level": "INFO"},
        "ai": {"handlers": ["console"], "level": "INFO"},
        "health": {"handlers": ["console"], "level": "INFO"},
        # Em DEBUG o urllib3 escreve o caminho e a query de cada chamada, e a da Pluggy
        # leva o itemId.
        "urllib3": {"level": "WARNING"},
        # Os avisos do pypdf podem citar pedaços de um laudo (CA-10.16).
        "pypdf": {"level": "CRITICAL"},
    },
}

# API (DRF): nega por padrão.
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["base.authentication.SessionAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "base.exceptions.exception_handler",
    # Proxies confiáveis na frente do Django, para achar o IP do cliente (RF01.4).
    # 0 usa o REMOTE_ADDR e ignora o X-Forwarded-For, que o cliente escreve como quiser.
    "NUM_PROXIES": env_int("NUM_PROXIES", 0),
    "TEST_REQUEST_DEFAULT_FORMAT": "json",
}

# Esquema OpenAPI. A rota /api/v1/schema/ só existe em desenvolvimento.
SERVE_API_SCHEMA = DEBUG
SPECTACULAR_SETTINGS = {
    "TITLE": "SIGP API",
    "DESCRIPTION": "API do Sistema Inteligente de Gestão Pessoal.",
    "VERSION": "1.0.0",
    # Há dois campos "status" nas Finanças, com escolhas diferentes. A categoria dos
    # documentos aparece em dois componentes (o do envio tem o arquivo obrigatório).
    "ENUM_NAME_OVERRIDES": {
        "DocumentCategoryEnum": "documents.models.Document.Category",
        "ResultStatusEnum": "health.services.ResultStatus",
        "TransactionStatusEnum": "finances.models.FinanceTransaction.Status",
        "SyncStatusEnum": "finances.models.FinanceSyncState.Status",
    },
    "SERVE_INCLUDE_SCHEMA": False,
    "SERVE_PERMISSIONS": ["rest_framework.permissions.IsAuthenticated"],
    "SERVE_AUTHENTICATION": ["base.authentication.SessionAuthentication"],
    "APPEND_COMPONENTS": {
        "schemas": {
            "ApiError": {
                "type": "object",
                "description": "Formato único de erro da API (PRD §11.2).",
                "properties": {
                    "code": {"type": "string"},
                    "detail": {"type": "string"},
                    "fields": {
                        "type": "object",
                        "additionalProperties": {"type": "array", "items": {"type": "string"}},
                    },
                },
                "required": ["code", "detail", "fields"],
            }
        }
    },
}
