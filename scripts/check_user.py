#!/usr/bin/env python
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django.contrib.auth.models import User
from auth_app.api.views import build_auth_payload

# Find user 'kevin'
user = User.objects.filter(username='kevin').first()
if user:
    print(f"User found: {user.id}, {user.username}")
    payload = build_auth_payload(user)
    print(f"Auth payload: {payload}")
else:
    print("User 'kevin' not found")
    print("Available users:")
    for u in User.objects.all():
        print(f"  - {u.id}: {u.username}")
