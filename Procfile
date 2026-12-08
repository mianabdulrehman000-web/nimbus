web: gunicorn nimbus.wsgi --bind 0.0.0.0:$PORT
release: python manage.py migrate && python manage.py seed_defaults
