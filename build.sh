#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate

if [ "${DEMO_MODE:-False}" = "True" ]; then
    python manage.py setup_demo_environment --confirm-demo
fi
