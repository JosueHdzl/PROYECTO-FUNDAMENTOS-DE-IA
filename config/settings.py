import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get(
    'DJANGO_SECRET_KEY',
    'utsc-inscripcion-ia-local-key-2026-secure-production-default'
)

DEBUG = os.environ.get('DJANGO_DEBUG', 'True').lower() in ('true', '1', 'yes')

ALLOWED_HOSTS = ['*']

CSRF_TRUSTED_ORIGINS = [
    'http://localhost:8000',
    'https://localhost:8443',
    'http://127.0.0.1:8000',
    'https://127.0.0.1:8443',
    'http://0.0.0.0:8000',
    'https://0.0.0.0:8443',
    'http://192.168.38.140:8000',
    'https://192.168.38.140:8443',
    'https://pruebas.2072801.xyz',
    'http://pruebas.2072801.xyz',
    'https://*.2072801.xyz',
    'https://*.trycloudflare.com',
]
for _sub in range(0, 256):
    CSRF_TRUSTED_ORIGINS.append(f'http://192.168.{_sub}.1:8000')
    CSRF_TRUSTED_ORIGINS.append(f'https://192.168.{_sub}.1:8443')

SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
USE_X_FORWARDED_HOST = True

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'apps.aspirantes.apps.AspirantesConfig',
    'apps.panel_admin',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

USE_SQLITE_FALLBACK = os.environ.get('USE_SQLITE_FALLBACK', 'False').lower() in ('true', '1')

if USE_SQLITE_FALLBACK:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.mysql',
            'NAME': os.environ.get('DB_NAME', 'inscripcion_ia_db'),
            'USER': os.environ.get('DB_USER', 'admin_escolar'),
            'PASSWORD': os.environ.get('DB_PASSWORD', 'PasswordSegura2026!'),
            'HOST': os.environ.get('DB_HOST', 'db'),
            'PORT': os.environ.get('DB_PORT', '3306'),
            'OPTIONS': {
                'charset': 'utf8mb4',
                'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
            },
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 8},
    },
]

LANGUAGE_CODE = 'es-mx'
TIME_ZONE = 'America/Monterrey'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

ML_MODELS_DIR = BASE_DIR / 'ml_models'
TRAINING_DIR = BASE_DIR / 'training'

# Limite de carga de 15 MB por archivo
DATA_UPLOAD_MAX_MEMORY_SIZE = 15 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 15 * 1024 * 1024
MAX_UPLOAD_SIZE_BYTES = 15 * 1024 * 1024

URL_AVISO_PRIVACIDAD = os.environ.get(
    'URL_AVISO_PRIVACIDAD',
    'https://utsc.edu.mx/wp-content/uploads/2025/03/API-Autorizacion-de-Uso-de-Imagen.pdf'
)

URL_DOCUMENTO_SEGURIDAD = os.environ.get(
    'URL_DOCUMENTO_SEGURIDAD',
    'https://utsc.edu.mx/wp-content/uploads/2025/10/Documento_de_Seguridad-3.pdf'
)

SITE_BASE_URL = os.environ.get('SITE_BASE_URL', 'http://localhost:8000')

LOGIN_URL = '/login/'
LOGIN_REDIRECT_URL = '/expediente/'
LOGOUT_REDIRECT_URL = '/'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'structured': {
            'format': '[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s',
            'datefmt': '%Y-%m-%d %H:%M:%S',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'structured',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
}
