import io, os, secrets
from datetime import timedelta

import qrcode
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.core.mail import send_mail
from django.db.models import Count, Sum
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import RegisterForm
from .helpers import get_plan, log, unique_name, used_bytes, validate_upload
from .models import (ActivityLog, DownloadHistory, Folder, SharedLink,
                     StoredFile, SubscriptionPlan, Tutorial, UserProfile,
                     UserSubscription)
from django.contrib.auth.models import User

FAQS = [
    ("What is Nimbus?", "Nimbus is a cloud storage and file-sharing platform. Upload, organize and share files from anywhere using links and QR codes."),
    ("Do I need an account to download files?", "No. Anyone with a shared link or QR code can view the file information and download it as a guest — no account needed."),
    ("How do I upload files?", "Log in, open your dashboard, then drag and drop files into the upload area or click Browse. Multiple files are supported."),
    ("How do I share files?", "Click the Share button on any file. Nimbus generates a unique link and QR code you can copy, download or print."),
    ("How do QR codes work?", "Every sharing link gets a QR code automatically. Scanning it with a phone opens the shared-file page directly."),
    ("Which file formats are supported?", "PDFs, Office documents, images, videos, audio, archives, text files and most other formats — subject to your plan's size limits."),
    ("Is my data secure?", "Files are stored privately, never exposed by predictable URLs, passwords are hashed, and sharing uses secure random tokens you can disable, expire or password-protect."),
    ("Can I upgrade my storage plan?", "Yes — upgrade any time from the Storage page. New limits apply immediately."),
]

DEPLOY_STEPS = [
    ("Introduction to website deployment", "Deployment means publishing your Django project on a server so anyone can open it in a browser. Nimbus is split into the Django app, a PostgreSQL database, and file storage — each can live on a different free service.", "You do not need to buy anything to follow this guide.", "Mistake: assuming one free host must do everything. Free tiers are small; combining services is normal."),
    ("Requirements before deployment", "You need: a GitHub account, the Nimbus source code, a free hosting account (e.g. Render, Railway or PythonAnywhere), a free PostgreSQL database (e.g. Neon or Supabase), and S3-compatible object storage (e.g. Cloudflare R2 or Backblaze B2 free tiers).", "Create all accounts before you start so you are not blocked mid-way.", "Mistake: skipping the object storage. Free app hosts usually wipe local files on restart."),
    ("Preparing the project files", "Set DEBUG=False, generate a strong SECRET_KEY, add your domain to ALLOWED_HOSTS, run collectstatic, and make sure requirements.txt lists Django, gunicorn, psycopg, qrcode and Pillow.", "Keep a .env file locally — never commit real secrets to GitHub.", "Mistake: committing .env or the SQLite database to the repository."),
    ("Uploading the project to GitHub", "Create a new repository on GitHub, then push the project: git init, git add ., git commit, git remote add origin <repo-url>, git push -u origin main.", "Your .gitignore should exclude .env, db.sqlite3, media/ and __pycache__.", "Mistake: pushing the media folder — user files belong in object storage, not Git."),
    ("Creating a free hosting account", "Sign up to your chosen host with GitHub login where possible. Free tiers typically sleep when idle and have limited CPU/RAM — fine for demos and small projects.", "Verify what the free tier includes today; providers change limits often.", "Mistake: expecting unlimited storage or always-on performance from a free tier."),
    ("Connecting GitHub to the hosting provider", "In the hosting dashboard choose 'New Web Service', connect your GitHub account and select the Nimbus repository. The host will redeploy automatically on every push.", "Grant repository access only to the Nimbus repo, not all repos, if the option exists.", "Mistake: connecting the wrong branch — production should deploy from main."),
    ("Configuring the deployment settings", "Build command: pip install -r requirements.txt && python manage.py migrate && python manage.py collectstatic --noinput. Start command: gunicorn nimbus.wsgi. Runtime: Python 3.12.", "Add a Procfile or the host's equivalent if your provider asks for one.", "Mistake: using the Django development server (runserver) in production."),
    ("Setting environment variables", "In the host's Environment settings add: DJANGO_SECRET_KEY, DJANGO_DEBUG=0, DJANGO_ALLOWED_HOSTS=yourdomain, DATABASE_URL (from your database provider), and your storage credentials (AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_STORAGE_BUCKET_NAME).", "Nimbus reads DATABASE_URL automatically and switches to PostgreSQL when it is set.", "Mistake: pasting secrets into code or screenshots."),
    ("Connecting a database", "Create a free PostgreSQL database on Neon or Supabase, copy its connection URL into DATABASE_URL, then redeploy so migrations run and create all Nimbus tables.", "Run the seed command (python manage.py seed_defaults) once to create the Free/Pro/Business plans and tutorials.", "Mistake: using SQLite in production — most free hosts wipe it on redeploy."),
    ("Configuring media and file storage", "Point Django file storage to your S3-compatible bucket so uploads survive restarts. In Nimbus, files are served through permission-checked views, so keep the bucket private.", "Cloudflare R2 and Backblaze B2 both have free tiers suitable for this.", "Mistake: making the bucket public — private files must never be reachable by guessing a URL."),
    ("Setting up the domain or free subdomain", "Use the free subdomain your host gives you (e.g. nimbus.onrender.com) or connect a custom domain and update ALLOWED_HOSTS. Sharing links and QR codes use whatever domain the site runs on.", "Regenerate QR codes after changing domains — old codes point at the old address.", "Mistake: forgetting to update ALLOWED_HOSTS after adding a custom domain."),
    ("Deploying the application", "Click Deploy / Create Web Service and watch the build logs. A successful deploy ends with gunicorn listening and no migration errors.", "First deploy can take several minutes — that is normal.", "Mistake: cancelling a slow first build; check the logs instead."),
    ("Testing registration and login", "Open the site, create a test account, check the verification email flow, log in and confirm you land on the dashboard.", "In production, configure a real email provider so verification and password-reset emails arrive.", "Mistake: testing only the homepage — always test a full account journey."),
    ("Testing file uploads", "Upload a PDF, an image and a larger file. Confirm progress, storage usage updating, and that the file still exists after a redeploy/restart.", "If files vanish after restart, storage is still on local disk — revisit step 10.", "Mistake: uploading only tiny test files; test near your plan's size limit too."),
    ("Testing file sharing and QR codes", "Share a file, open the link in a private/incognito window (as a guest), download it, scan the QR code with a phone, then disable the link and confirm it stops working.", "Guest download must work with no account — that is the core Nimbus journey.", "Mistake: testing the share link while logged in — always test logged out."),
    ("Troubleshooting common deployment errors", "DisallowedHost → fix ALLOWED_HOSTS. 500 on upload → check storage credentials and bucket permissions. Emails not arriving → check the email backend settings. Static files missing → run collectstatic and serve static files via the host or WhiteNoise.", "Read the host's deploy logs top to bottom; the first error is usually the real one.", "Mistake: changing ten settings at once — change one, redeploy, retest."),
]

# ---------------- public pages ----------------

def home(request):
    plans = SubscriptionPlan.objects.filter(is_active=True)
    return render(request, "core/home.html", {"plans": plans, "faqs": FAQS})

def pricing(request):
    plans = SubscriptionPlan.objects.filter(is_active=True)
    return render(request, "core/pricing.html", {"plans": plans})

def tutorials(request):
    return render(request, "core/tutorials.html", {"tutorials": Tutorial.objects.filter(is_published=True)})

def deploy_guide(request):
    return render(request, "core/deploy.html", {"steps": DEPLOY_STEPS})

def static_page(request, page):
    return render(request, f"core/{page}.html")

# ---------------- auth ----------------

def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        profile = UserProfile.objects.create(user=user, verify_token=secrets.token_urlsafe(32))
        free = SubscriptionPlan.objects.filter(slug="free").first()
        if free:
            UserSubscription.objects.create(user=user, plan=free)
        link = request.build_absolute_uri(reverse("verify_email", args=[profile.verify_token]))
        send_mail("Verify your Nimbus account",
                  f"Welcome to Nimbus!\n\nConfirm your email address by opening this link:\n{link}\n",
                  None, [user.email], fail_silently=True)
        log(user, "register")
        messages.success(request, "Account created. Please check your email to verify your address, then log in.")
        return redirect("login")
    return render(request, "registration/register.html", {"form": form})

def verify_email(request, token):
    profile = get_object_or_404(UserProfile, verify_token=token)
    profile.email_verified = True
    profile.verify_token = ""
    profile.save()
    messages.success(request, "Email verified. You can now log in.")
    return redirect("login")

# ---------------- dashboard ----------------

@login_required
def dashboard(request):
    user = request.user
    plan = get_plan(user)
    files = StoredFile.objects.filter(owner=user, in_trash=False)
    used = used_bytes(user)
    ctx = {
        "plan": plan, "used": used,
        "available": max(plan.storage_bytes - used, 0) if plan else 0,
        "pct": round(used * 100 / plan.storage_bytes, 1) if plan and plan.storage_bytes else 0,
        "total_files": files.count(),
        "total_folders": Folder.objects.filter(owner=user, in_trash=False).count(),
        "total_shared": SharedLink.objects.filter(file__owner=user, is_active=True).count(),
        "recent": files[:8],
    }
    return render(request, "core/dashboard.html", ctx)

@login_required
def my_files(request, folder_id=None):
    user = request.user
    folder = None
    if folder_id:
        folder = get_object_or_404(Folder, id=folder_id, owner=user, in_trash=False)
    q = request.GET.get("q", "").strip()
    sort = request.GET.get("sort", "-uploaded_at")
    if sort not in ("name", "-name", "size", "-size", "uploaded_at", "-uploaded_at"):
        sort = "-uploaded_at"
    files = StoredFile.objects.filter(owner=user, folder=folder, in_trash=False)
    folders = Folder.objects.filter(owner=user, parent=folder, in_trash=False)
    if q:
        files = files.filter(name__icontains=q)
        folders = folders.filter(name__icontains=q)
    ctx = {"folder": folder, "files": files.order_by(sort), "folders": folders,
           "all_folders": Folder.objects.filter(owner=user, in_trash=False),
           "q": q, "sort": sort, "plan": get_plan(user)}
    return render(request, "core/files.html", ctx)

@login_required
def recent_files(request):
    files = StoredFile.objects.filter(owner=request.user, in_trash=False)[:30]
    return render(request, "core/recent.html", {"files": files})

@login_required
def shared_files(request):
    links = SharedLink.objects.filter(file__owner=request.user).select_related("file").order_by("-created_at")
    return render(request, "core/shared.html", {"links": links})

@login_required
def storage_page(request):
    user = request.user
    plan = get_plan(user)
    used = used_bytes(user)
    plans = SubscriptionPlan.objects.filter(is_active=True)
    return render(request, "core/storage.html", {
        "plan": plan, "used": used, "plans": plans,
        "available": max(plan.storage_bytes - used, 0) if plan else 0,
        "pct": round(used * 100 / plan.storage_bytes, 1) if plan and plan.storage_bytes else 0})

@login_required
@require_POST
def change_plan(request, slug):
    plan = get_object_or_404(SubscriptionPlan, slug=slug, is_active=True)
    sub, _ = UserSubscription.objects.get_or_create(user=request.user, defaults={"plan": plan})
    sub.plan = plan; sub.is_active = True; sub.save()
    log(request.user, "plan_change", plan.name)
    messages.success(request, f"You are now on the {plan.name} plan. New limits apply immediately.")
    return redirect("storage")

@login_required
def account_settings(request):
    if request.method == "POST":
        request.user.first_name = request.POST.get("first_name", "")[:30]
        request.user.last_name = request.POST.get("last_name", "")[:30]
        request.user.save()
        messages.success(request, "Settings saved.")
        return redirect("settings")
    return render(request, "core/settings.html", {"plan": get_plan(request.user)})

# ---------------- uploads & file actions ----------------

@login_required
@require_POST
def upload(request):
    user = request.user
    plan = get_plan(user)
    folder = None
    fid = request.POST.get("folder")
    if fid:
        folder = Folder.objects.filter(id=fid, owner=user, in_trash=False).first()
    results = []
    for f in request.FILES.getlist("files"):
        err = validate_upload(user, plan, f.name, f.size)
        if err:
            results.append({"name": f.name, "ok": False, "error": err})
            continue
        sf = StoredFile(owner=user, folder=folder, name=unique_name(user, folder, f.name),
                        size=f.size, content_type=f.content_type or "")
        sf.file.save(sf.name, f, save=False)
        sf.save()
        log(user, "upload", sf.name)
        results.append({"name": sf.name, "ok": True, "id": sf.id})
    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JsonResponse({"results": results})
    for r in results:
        (messages.success if r["ok"] else messages.error)(
            request, f"Uploaded {r['name']}" if r["ok"] else f"{r['name']}: {r['error']}")
    return redirect("folder", folder_id=folder.id) if folder else redirect("files")

def _serve_file(sf, as_attachment, request=None, link=None):
    if not sf.file:
        raise Http404
    resp = FileResponse(sf.file.open("rb"), as_attachment=as_attachment, filename=sf.name)
    if not as_attachment and sf.content_type:
        resp["Content-Type"] = sf.content_type
    return resp

@login_required
def download_file(request, file_id):
    sf = get_object_or_404(StoredFile, id=file_id, owner=request.user)
    return _serve_file(sf, True)

@login_required
def preview_file(request, file_id):
    sf = get_object_or_404(StoredFile, id=file_id, owner=request.user)
    return _serve_file(sf, False)

@login_required
@require_POST
def rename_file(request, file_id):
    sf = get_object_or_404(StoredFile, id=file_id, owner=request.user)
    name = request.POST.get("name", "").strip()
    if name:
        sf.name = name[:255]; sf.save()
        messages.success(request, "File renamed.")
    return redirect(request.POST.get("next") or "files")

@login_required
@require_POST
def move_file(request, file_id):
    sf = get_object_or_404(StoredFile, id=file_id, owner=request.user)
    fid = request.POST.get("folder")
    sf.folder = Folder.objects.filter(id=fid, owner=request.user).first() if fid else None
    sf.name = unique_name(request.user, sf.folder, sf.name) if sf.folder else sf.name
    sf.save()
    messages.success(request, "File moved.")
    return redirect("files")

@login_required
@require_POST
def trash_file(request, file_id):
    sf = get_object_or_404(StoredFile, id=file_id, owner=request.user)
    sf.in_trash = True; sf.trashed_at = timezone.now(); sf.save()
    log(request.user, "trash", sf.name)
    messages.success(request, "Moved to Trash. You can restore it from Trash.")
    return redirect(request.POST.get("next") or "files")

@login_required
def trash(request):
    files = StoredFile.objects.filter(owner=request.user, in_trash=True)
    folders = Folder.objects.filter(owner=request.user, in_trash=True)
    return render(request, "core/trash.html", {"files": files, "folders": folders})

@login_required
@require_POST
def restore_file(request, file_id):
    sf = get_object_or_404(StoredFile, id=file_id, owner=request.user, in_trash=True)
    sf.in_trash = False; sf.trashed_at = None; sf.save()
    messages.success(request, "File restored.")
    return redirect("trash")

@login_required
@require_POST
def delete_file_forever(request, file_id):
    sf = get_object_or_404(StoredFile, id=file_id, owner=request.user, in_trash=True)
    sf.file.delete(save=False); sf.delete()
    messages.success(request, "File permanently deleted.")
    return redirect("trash")

# ---------------- folders ----------------

@login_required
@require_POST
def create_folder(request):
    name = request.POST.get("name", "").strip()
    parent = None
    pid = request.POST.get("parent")
    if pid:
        parent = Folder.objects.filter(id=pid, owner=request.user, in_trash=False).first()
    if name:
        Folder.objects.create(owner=request.user, name=name[:255], parent=parent)
        log(request.user, "folder_create", name)
        messages.success(request, "Folder created.")
    return redirect("folder", folder_id=parent.id) if parent else redirect("files")

@login_required
@require_POST
def rename_folder(request, folder_id):
    folder = get_object_or_404(Folder, id=folder_id, owner=request.user)
    name = request.POST.get("name", "").strip()
    if name:
        folder.name = name[:255]; folder.save()
        messages.success(request, "Folder renamed.")
    return redirect("files")

@login_required
@require_POST
def delete_folder(request, folder_id):
    folder = get_object_or_404(Folder, id=folder_id, owner=request.user)
    folder.in_trash = True; folder.save()
    StoredFile.objects.filter(folder=folder, owner=request.user).update(in_trash=True, trashed_at=timezone.now())
    messages.success(request, "Folder moved to Trash.")
    return redirect("files")

@login_required
@require_POST
def restore_folder(request, folder_id):
    folder = get_object_or_404(Folder, id=folder_id, owner=request.user, in_trash=True)
    folder.in_trash = False; folder.save()
    StoredFile.objects.filter(folder=folder, owner=request.user).update(in_trash=False, trashed_at=None)
    messages.success(request, "Folder restored.")
    return redirect("trash")

@login_required
@require_POST
def delete_folder_forever(request, folder_id):
    folder = get_object_or_404(Folder, id=folder_id, owner=request.user, in_trash=True)
    for sf in StoredFile.objects.filter(folder=folder, owner=request.user):
        sf.file.delete(save=False); sf.delete()
    folder.delete()
    messages.success(request, "Folder permanently deleted.")
    return redirect("trash")

# ---------------- sharing ----------------

@login_required
@require_POST
def share_create(request, file_id):
    sf = get_object_or_404(StoredFile, id=file_id, owner=request.user, in_trash=False)
    link, created = SharedLink.objects.get_or_create(file=sf)
    link.is_active = True; link.save()
    log(request.user, "share_create", sf.name)
    return redirect("share_detail", file_id=sf.id)

@login_required
def share_detail(request, file_id):
    sf = get_object_or_404(StoredFile, id=file_id, owner=request.user)
    link = getattr(sf, "share_link", None)
    url = request.build_absolute_uri(reverse("share_public", args=[link.token])) if link else ""
    return render(request, "core/share_detail.html",
                  {"file": sf, "link": link, "share_url": url, "plan": get_plan(request.user)})

@login_required
@require_POST
def share_update(request, file_id):
    sf = get_object_or_404(StoredFile, id=file_id, owner=request.user)
    link = get_object_or_404(SharedLink, file=sf)
    plan = get_plan(request.user)
    pw = request.POST.get("password", "")
    if pw and not plan.allow_password_links:
        messages.error(request, f"Password-protected links require a plan with that feature (your plan: {plan.name}).")
        return redirect("share_detail", file_id=sf.id)
    link.set_password(pw)
    exp = request.POST.get("expires_at", "")
    if exp:
        if not plan.allow_expiry_links:
            messages.error(request, "Link expiration requires a plan with that feature.")
            return redirect("share_detail", file_id=sf.id)
        from django.utils.dateparse import parse_datetime
        link.expires_at = parse_datetime(exp.replace("T", " "))
        if link.expires_at and timezone.is_naive(link.expires_at):
            link.expires_at = timezone.make_aware(link.expires_at)
    elif "clear_expiry" in request.POST:
        link.expires_at = None
    md = request.POST.get("max_downloads", "")
    link.max_downloads = int(md) if md.isdigit() else None
    link.save()
    messages.success(request, "Sharing settings updated.")
    return redirect("share_detail", file_id=sf.id)

@login_required
@require_POST
def share_regenerate(request, file_id):
    sf = get_object_or_404(StoredFile, id=file_id, owner=request.user)
    link = get_object_or_404(SharedLink, file=sf)
    link.token = secrets.token_urlsafe(24); link.code = ""; link.download_count = 0; link.save()
    messages.success(request, "New sharing link and code generated. The old link and code no longer work.")
    return redirect("share_detail", file_id=sf.id)

@login_required
@require_POST
def share_disable(request, file_id):
    sf = get_object_or_404(StoredFile, id=file_id, owner=request.user)
    link = get_object_or_404(SharedLink, file=sf)
    link.is_active = not link.is_active; link.save()
    messages.success(request, "Sharing disabled." if not link.is_active else "Sharing enabled.")
    return redirect(request.POST.get("next") or "shared")

@login_required
def share_qr(request, file_id):
    sf = get_object_or_404(StoredFile, id=file_id, owner=request.user)
    link = get_object_or_404(SharedLink, file=sf)
    url = request.build_absolute_uri(reverse("share_public", args=[link.token]))
    img = qrcode.make(url)
    buf = io.BytesIO(); img.save(buf, format="PNG")
    resp = HttpResponse(buf.getvalue(), content_type="image/png")
    if request.GET.get("download"):
        resp["Content-Disposition"] = f'attachment; filename="nimbus-qr-{sf.id}.png"'
    return resp

# ---------------- receive with a code (guest) ----------------

def receive_code(request):
    error = ""
    if request.method == "POST":
        raw = request.POST.get("code", "")
        code = "".join(raw.split()).replace("-", "").upper()
        link = SharedLink.objects.filter(code=code).first() if code else None
        if link:
            return redirect(reverse("share_public", args=[link.token]))
        error = "That code doesn't match any shared file. Check the code and try again."
    return render(request, "core/receive.html", {"error": error})

# ---------------- public share (guest) ----------------

def _public_link(request, token):
    link = get_object_or_404(SharedLink, token=token)
    if not link.is_usable():
        return link, False
    if link.password_hash:
        if request.session.get(f"share_ok_{link.id}"):
            return link, True
        if request.method == "POST" and link.check_password(request.POST.get("password", "")):
            request.session[f"share_ok_{link.id}"] = True
            return link, True
        return link, False
    return link, True

def share_public(request, token):
    link, ok = _public_link(request, token)
    needs_password = bool(link.password_hash) and not ok
    unavailable = not link.is_usable()
    wrong = request.method == "POST" and needs_password
    return render(request, "core/share_public.html", {
        "link": link, "file": link.file, "ok": ok and not unavailable,
        "needs_password": needs_password, "unavailable": unavailable, "wrong_password": wrong})

def share_download(request, token):
    link, ok = _public_link(request, token)
    if not ok or not link.is_usable():
        raise Http404
    link.download_count += 1; link.save(update_fields=["download_count"])
    DownloadHistory.objects.create(link=link,
        ip_address=request.META.get("REMOTE_ADDR"),
        user_agent=request.META.get("HTTP_USER_AGENT", "")[:250])
    return _serve_file(link.file, True)

def share_preview(request, token):
    link, ok = _public_link(request, token)
    if not ok or not link.is_usable():
        raise Http404
    return _serve_file(link.file, False)

# ---------------- admin dashboard ----------------

@staff_member_required
def admin_dashboard(request):
    ctx = {
        "users": User.objects.count(),
        "files": StoredFile.objects.count(),
        "links": SharedLink.objects.count(),
        "downloads": DownloadHistory.objects.count(),
        "storage_used": StoredFile.objects.aggregate(t=Sum("size"))["t"] or 0,
        "recent_users": User.objects.order_by("-date_joined")[:8],
        "recent_files": StoredFile.objects.select_related("owner")[:8],
        "activity": ActivityLog.objects.select_related("user")[:12],
        "plans": SubscriptionPlan.objects.all(),
    }
    return render(request, "core/admin_dashboard.html", ctx)

@staff_member_required
def admin_users(request):
    users = User.objects.select_related("profile", "subscription__plan").order_by("-date_joined")
    return render(request, "core/admin_users.html", {"users": users})

@staff_member_required
@require_POST
def admin_user_toggle(request, user_id):
    u = get_object_or_404(User, id=user_id)
    if u != request.user:
        u.is_active = not u.is_active; u.save()
        messages.success(request, f"{u.email} {'suspended' if not u.is_active else 'reactivated'}.")
    return redirect("admin_users")

@staff_member_required
@require_POST
def admin_user_delete(request, user_id):
    u = get_object_or_404(User, id=user_id)
    if u != request.user:
        u.delete(); messages.success(request, "User deleted.")
    return redirect("admin_users")
