"""Optional local PostgreSQL settings, independent of the default SQLite database."""

import os

from .settings import *  # noqa: F403

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ['BLOGICUM_DB_NAME'],
        'USER': os.environ['PGUSER'],
        'HOST': os.environ.get('PGHOST', '127.0.0.1'),
        'PORT': os.environ.get('PGPORT', '5432'),
        # Let libpq resolve the password from PGPASSWORD or a local password file.
    }
}
