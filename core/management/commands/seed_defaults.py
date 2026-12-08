from django.core.management.base import BaseCommand
from core.models import SubscriptionPlan, Tutorial

PLANS = [
    dict(slug="free", name="Free", price_monthly=0, price_yearly=0,
         storage_bytes=2 * 1024**3, max_file_bytes=100 * 1024**2,
         allow_password_links=False, allow_expiry_links=False, sort_order=0,
         features="2 GB cloud storage\nUpload multiple file formats\nCreate folders\nSharing links & QR codes\nBasic file management"),
    dict(slug="pro", name="Pro", price_monthly=6, price_yearly=60,
         storage_bytes=200 * 1024**3, max_file_bytes=2 * 1024**3,
         allow_password_links=True, allow_expiry_links=True, sort_order=1,
         features="200 GB cloud storage\nFiles up to 2 GB\nPassword-protected sharing\nLink expiration & download limits\nPriority upload & download"),
    dict(slug="business", name="Business", price_monthly=15, price_yearly=150,
         storage_bytes=2 * 1024**4, max_file_bytes=10 * 1024**3,
         allow_password_links=True, allow_expiry_links=True, sort_order=2,
         features="2 TB cloud storage\nFiles up to 10 GB\nTeam collaboration\nMultiple users\nAdvanced sharing permissions\nAdministrative controls"),
]
TUTORIALS = [
    ("How to Create a Nimbus Account", "Register, verify your email and set up your personal cloud in under two minutes.", "2:10"),
    ("How to Log In", "Log in securely, use Remember Me, and reset a forgotten password.", "1:25"),
    ("How to Upload Documents", "Drag and drop or browse to upload documents, with progress and cancellation.", "2:40"),
    ("How to Create and Manage Folders", "Create, rename, nest and organize folders to keep your cloud tidy.", "3:05"),
    ("How to Upload Multiple Files", "Select or drag many files at once and watch them upload together.", "1:50"),
    ("How to Generate a Sharing Link", "Turn any file into a secure shareable link with one click.", "1:35"),
    ("How to Generate and Download a QR Code", "Get the QR code for any shared file and download or print it.", "1:45"),
    ("How to Share Files with Other People", "Send links by email, chat or QR code — recipients need no account.", "2:20"),
    ("How to Download Shared Files", "Open a shared link as a guest and download the file instantly.", "1:15"),
    ("How to Manage Your Storage", "Read your storage usage, see what is using space, and upgrade your plan.", "2:00"),
    ("How to Delete and Restore Files", "Move files to Trash, restore them, or delete them permanently.", "1:55"),
]

class Command(BaseCommand):
    help = "Create default subscription plans and tutorial entries"
    def handle(self, *args, **opts):
        for p in PLANS:
            SubscriptionPlan.objects.update_or_create(slug=p["slug"], defaults=p)
        for i, (title, desc, dur) in enumerate(TUTORIALS):
            from django.utils.text import slugify
            Tutorial.objects.update_or_create(slug=slugify(title), defaults={
                "title": title, "description": desc, "duration": dur, "sort_order": i})
        self.stdout.write(self.style.SUCCESS("Seeded plans and tutorials."))
