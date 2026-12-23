"""Django settings for ChakraView."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.getenv(
    "SECRET_KEY",
    "django-insecure-chakraview-dev-key-change-in-production",
)

DEBUG = os.getenv("DEBUG", "True").lower() in {"1", "true", "yes", "on"}

ALLOWED_HOSTS = [
    h.strip()
    for h in os.getenv("ALLOWED_HOSTS", "127.0.0.1,localhost").split(",")
    if h.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    # ChakraView apps
    "apps.data_sources",
    "apps.cyclones",
    "apps.forecasts",
    "apps.satellite",
    "apps.analytics",
    "apps.dashboard",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.dashboard.services.global_context",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# Database configuration: SQLite by default for zero-friction local dev;
# switch to PostgreSQL by setting DB_ENGINE=postgresql in .env.
DB_ENGINE = os.getenv("DB_ENGINE", "sqlite").lower()

if DB_ENGINE in {"postgres", "postgresql"}:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.getenv("DB_NAME", "chakraview"),
            "USER": os.getenv("DB_USER", "postgres"),
            "PASSWORD": os.getenv("DB_PASSWORD", ""),
            "HOST": os.getenv("DB_HOST", "localhost"),
            "PORT": os.getenv("DB_PORT", "5432"),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.AllowAny",
    ],
}

# Real Satellite & Cyclone Data Source Endpoints
DATA_SOURCES = {
    "NASA_GIBS_WMTS_URL": os.getenv(
        "NASA_GIBS_WMTS_URL",
        "https://gibs-{s}.earthdata.nasa.gov/wmts/epsg3857/best",
    ),
    "NASA_GIBS_CAPABILITIES_URL": os.getenv(
        "NASA_GIBS_CAPABILITIES_URL",
        "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/1.0.0/WMTSCapabilities.xml",
    ),
    "NASA_WORLDVIEW_SNAPSHOT_URL": os.getenv(
        "NASA_WORLDVIEW_SNAPSHOT_URL",
        "https://wvs.earthdata.nasa.gov/api/v1/snapshot",
    ),
    "NOAA_NHC_CURRENT_STORMS_URL": os.getenv(
        "NOAA_NHC_CURRENT_STORMS_URL",
        "https://www.nhc.noaa.gov/CurrentStorms.json",
    ),
    "NOAA_NHC_RSS_AT_URL": os.getenv(
        "NOAA_NHC_RSS_AT_URL",
        "https://www.nhc.noaa.gov/index-at.xml",
    ),
    "NOAA_NHC_RSS_EP_URL": os.getenv(
        "NOAA_NHC_RSS_EP_URL",
        "https://www.nhc.noaa.gov/index-ep.xml",
    ),
    "NOAA_NHC_RSS_CP_URL": os.getenv(
        "NOAA_NHC_RSS_CP_URL",
        "https://www.nhc.noaa.gov/index-cp.xml",
    ),
    "NOAA_IBTRACS_LAST3_URL": os.getenv(
        "NOAA_IBTRACS_LAST3_URL",
        "https://www.ncei.noaa.gov/data/international-best-track-archive-for-climate-stewardship-ibtracs/v04r01/access/csv/ibtracs.last3years.list.v04r01.csv",
    ),
    "NOAA_IBTRACS_NI_URL": os.getenv(
        "NOAA_IBTRACS_NI_URL",
        "https://www.ncei.noaa.gov/data/international-best-track-archive-for-climate-stewardship-ibtracs/v04r01/access/csv/ibtracs.NI.list.v04r01.csv",
    ),
    "IMD_CAP_RSS_URL": os.getenv(
        "IMD_CAP_RSS_URL",
        "https://cap-sources.s3.amazonaws.com/in-imd-en/rss.xml",
    ),
    "IMD_RSMC_URL": os.getenv(
        "IMD_RSMC_URL",
        "https://rsmcnewdelhi.imd.gov.in/",
    ),
    "TIMEOUT": int(os.getenv("DATA_SYNC_TIMEOUT_SECONDS", "25")),
    "USER_AGENT": "ChakraView/1.0 (+https://github.com/hiteshjadhav29/CharkraView; capstone cyclone monitoring)",
}

# Logging configuration writing sync history to logs/sync.log
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
SYNC_LOG_PATH = LOG_DIR / "sync.log"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "standard": {
            "format": "[{asctime}] {levelname} {name}: {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "standard",
        },
        "sync_file": {
            "class": "logging.FileHandler",
            "filename": str(SYNC_LOG_PATH),
            "encoding": "utf-8",
            "formatter": "standard",
        },
    },
    "loggers": {
        "chakraview.sync": {
            "handlers": ["console", "sync_file"],
            "level": "INFO",
            "propagate": False,
        },
        "apps": {
            "handlers": ["console", "sync_file"],
            "level": "INFO",
            "propagate": False,
        },
    },
}
