import os
from django.conf import settings
from django.db.models import Sum
from .models import StoredFile, UserSubscription, SubscriptionPlan, ActivityLog

# Configurable upload policy: extensions blocked for safety; everything else allowed
# subject to the user's plan size limits (admins can tighten this list in settings/env).
BLOCKED_EXTENSIONS = {".exe", ".dll", ".bat", ".sh", ".com", ".msi", ".scr", ".ps1", ".vbs", ".js", ".jar"}

def get_plan(user):
    sub = UserSubscription.objects.filter(user=user, is_active=True).select_related("plan").first()
    if sub:
        return sub.plan
    return SubscriptionPlan.objects.filter(slug="free").first()

def used_bytes(user):
    return StoredFile.objects.filter(owner=user, in_trash=False).aggregate(t=Sum("size"))["t"] or 0

def validate_upload(user, plan, filename, size):
    ext = os.path.splitext(filename)[1].lower()
    if ext in BLOCKED_EXTENSIONS:
        return f"Files of type {ext} are not allowed."
    if size > plan.max_file_bytes:
        return f"File exceeds your {plan.name} plan limit of {plan.max_file_bytes // (1024**2)} MB per file."
    if used_bytes(user) + size > plan.storage_bytes:
        return f"Not enough storage left on your {plan.name} plan."
    return None

def unique_name(user, folder, filename):
    """Duplicate filename handling: append (1), (2), ... within the same folder."""
    base, ext = os.path.splitext(filename)
    candidate, i = filename, 1
    while StoredFile.objects.filter(owner=user, folder=folder, name=candidate, in_trash=False).exists():
        candidate = f"{base} ({i}){ext}"; i += 1
    return candidate

def log(user, action, detail=""):
    ActivityLog.objects.create(user=user, action=action, detail=detail[:250])
