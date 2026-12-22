#!/bin/sh
# Prepara o container e executa o comando recebido (PRD §16.5).
set -eu

python manage.py wait_for_db
python manage.py migrate_with_lock
python manage.py collectstatic --noinput

exec "$@"
