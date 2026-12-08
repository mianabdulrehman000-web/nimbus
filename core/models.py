import secrets
from django.conf import settings
from django.contrib.auth.hashers import make_password, check_password
from django.db import models
from django.utils import timezone


def gb(n):
    return int(n * 1024 ** 3)

class SubscriptionPlan(models.Model):
    """Configurable from the admin dashboard — nothing about pricing/limits is hardcoded in views."""
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(unique=True)
    price_monthly = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    price_yearly = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    storage_bytes = models.BigIntegerField(default=gb(2))
    max_file_bytes = models.BigIntegerField(default=100 * 1024 ** 2)
    max_downloads_per_link = models.IntegerField(null=True, blank=True, help_text="Blank = unlimited")
    allow_password_links = models.BooleanField(default=False)
    allow_expiry_links = models.BooleanField(default=False)
    features = models.TextField(blank=True, help_text="One feature per line")
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order"]
    def __str__(self):
        return self.name
    def feature_list(self):
        return [f.strip() for f in self.features.splitlines() if f.strip()]


class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    email_verified = models.BooleanField(default=False)
    verify_token = models.CharField(max_length=64, blank=True, db_index=True)
    avatar_color = models.CharField(max_length=7, default="#2563eb")
    def __str__(self):
        return f"Profile({self.user.username})"


class UserSubscription(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="subscription")
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.PROTECT, related_name="subscriptions")
    started_at = models.DateTimeField(auto_now_add=True)
    renews_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    class Meta:
        indexes = [models.Index(fields=["user", "is_active"])]


class Folder(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="folders")
    name = models.CharField(max_length=255)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE, related_name="children")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    in_trash = models.BooleanField(default=False)

    class Meta:
        ordering = ["name"]
        indexes = [models.Index(fields=["owner", "parent"])]
    def __str__(self):
        return self.name
    def path(self):
        parts, node = [self.name], self.parent
        while node:
            parts.append(node.name); node = node.parent
        return " / ".join(reversed(parts))


def upload_path(instance, filename):
    # Private, non-guessable storage path; never exposed in any URL.
    return f"private/u{instance.owner_id}/{secrets.token_hex(8)}/{filename}"

class StoredFile(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="files")
    folder = models.ForeignKey(Folder, null=True, blank=True, on_delete=models.SET_NULL, related_name="files")
    name = models.CharField(max_length=255)
    file = models.FileField(upload_to=upload_path)
    size = models.BigIntegerField(default=0)
    content_type = models.CharField(max_length=120, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    in_trash = models.BooleanField(default=False)
    trashed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-uploaded_at"]
        indexes = [models.Index(fields=["owner", "in_trash"]), models.Index(fields=["owner", "folder"])]
    def __str__(self):
        return self.name
    @property
    def extension(self):
        return self.name.rsplit(".", 1)[-1].lower() if "." in self.name else ""
    def kind(self):
        e = self.extension
        if e in ("jpg", "jpeg", "png", "gif", "svg", "webp", "bmp"): return "image"
        if e == "pdf": return "pdf"
        if e in ("mp4", "mov", "webm"): return "video"
        if e in ("mp3", "wav", "ogg"): return "audio"
        if e in ("txt", "md", "csv", "log"): return "text"
        if e in ("zip", "rar", "7z", "tar", "gz"): return "archive"
        if e in ("doc", "docx"): return "word"
        if e in ("xls", "xlsx"): return "excel"
        if e in ("ppt", "pptx"): return "slides"
        return "file"


CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


def generate_share_code():
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(6))


class SharedLink(models.Model):
    file = models.OneToOneField(StoredFile, on_delete=models.CASCADE, related_name="share_link")
    token = models.CharField(max_length=64, unique=True, db_index=True)
    code = models.CharField(max_length=6, unique=True, db_index=True, blank=True)
    is_active = models.BooleanField(default=True)
    password_hash = models.CharField(max_length=255, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    max_downloads = models.PositiveIntegerField(null=True, blank=True)
    download_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.token:
            self.token = secrets.token_urlsafe(24)
        if not self.code:
            code = generate_share_code()
            while SharedLink.objects.filter(code=code).exclude(pk=self.pk).exists():
                code = generate_share_code()
            self.code = code
        super().save(*args, **kwargs)

    @property
    def code_display(self):
        return f"{self.code[:3]}-{self.code[3:]}" if self.code else ""
    def set_password(self, raw):
        self.password_hash = make_password(raw) if raw else ""
    def check_password(self, raw):
        return not self.password_hash or check_password(raw, self.password_hash)
    def is_expired(self):
        return self.expires_at is not None and timezone.now() > self.expires_at
    def downloads_exhausted(self):
        return self.max_downloads is not None and self.download_count >= self.max_downloads
    def is_usable(self):
        return self.is_active and not self.is_expired() and not self.downloads_exhausted() and not self.file.in_trash


class DownloadHistory(models.Model):
    link = models.ForeignKey(SharedLink, on_delete=models.CASCADE, related_name="downloads")
    downloaded_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    class Meta:
        ordering = ["-downloaded_at"]


class Tutorial(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    duration = models.CharField(max_length=20, blank=True, default="—")
    video_url = models.URLField(blank=True, help_text="Embed URL of the tutorial video; blank = placeholder awaiting upload")
    thumbnail = models.ImageField(upload_to="tutorial_thumbs/", null=True, blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True)
    class Meta:
        ordering = ["sort_order"]
    def __str__(self):
        return self.title


class ActivityLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=80)
    detail = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-created_at"]
