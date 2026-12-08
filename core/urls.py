from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("pricing/", views.pricing, name="pricing"),
    path("tutorials/", views.tutorials, name="tutorials"),
    path("deployment-guide/", views.deploy_guide, name="deploy_guide"),
    path("privacy/", views.static_page, {"page": "privacy"}, name="privacy"),
    path("terms/", views.static_page, {"page": "terms"}, name="terms"),
    path("contact/", views.static_page, {"page": "contact"}, name="contact"),
    path("about/", views.static_page, {"page": "about"}, name="about"),

    path("register/", views.register, name="register"),
    path("verify-email/<str:token>/", views.verify_email, name="verify_email"),
    path("login/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("password-reset/", auth_views.PasswordResetView.as_view(template_name="registration/password_reset.html"), name="password_reset"),
    path("password-reset/done/", auth_views.PasswordResetDoneView.as_view(template_name="registration/password_reset_done.html"), name="password_reset_done"),
    path("reset/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(template_name="registration/password_reset_confirm.html"), name="password_reset_confirm"),
    path("reset/done/", auth_views.PasswordResetCompleteView.as_view(template_name="registration/password_reset_complete.html"), name="password_reset_complete"),
    path("password-change/", auth_views.PasswordChangeView.as_view(template_name="registration/password_change.html"), name="password_change"),
    path("password-change/done/", auth_views.PasswordChangeDoneView.as_view(template_name="registration/password_reset_complete.html"), name="password_change_done"),

    path("dashboard/", views.dashboard, name="dashboard"),
    path("files/", views.my_files, name="files"),
    path("files/folder/<int:folder_id>/", views.my_files, name="folder"),
    path("recent/", views.recent_files, name="recent"),
    path("shared/", views.shared_files, name="shared"),
    path("trash/", views.trash, name="trash"),
    path("storage/", views.storage_page, name="storage"),
    path("storage/change/<slug:slug>/", views.change_plan, name="change_plan"),
    path("settings/", views.account_settings, name="settings"),

    path("upload/", views.upload, name="upload"),
    path("files/<int:file_id>/download/", views.download_file, name="download_file"),
    path("files/<int:file_id>/preview/", views.preview_file, name="preview_file"),
    path("files/<int:file_id>/rename/", views.rename_file, name="rename_file"),
    path("files/<int:file_id>/move/", views.move_file, name="move_file"),
    path("files/<int:file_id>/trash/", views.trash_file, name="trash_file"),
    path("files/<int:file_id>/restore/", views.restore_file, name="restore_file"),
    path("files/<int:file_id>/delete-forever/", views.delete_file_forever, name="delete_file_forever"),

    path("folders/create/", views.create_folder, name="create_folder"),
    path("folders/<int:folder_id>/rename/", views.rename_folder, name="rename_folder"),
    path("folders/<int:folder_id>/delete/", views.delete_folder, name="delete_folder"),
    path("folders/<int:folder_id>/restore/", views.restore_folder, name="restore_folder"),
    path("folders/<int:folder_id>/delete-forever/", views.delete_folder_forever, name="delete_folder_forever"),

    path("files/<int:file_id>/share/", views.share_create, name="share_create"),
    path("files/<int:file_id>/share/view/", views.share_detail, name="share_detail"),
    path("files/<int:file_id>/share/update/", views.share_update, name="share_update"),
    path("files/<int:file_id>/share/regenerate/", views.share_regenerate, name="share_regenerate"),
    path("files/<int:file_id>/share/toggle/", views.share_disable, name="share_toggle"),
    path("files/<int:file_id>/share/qr/", views.share_qr, name="share_qr"),

    path("receive/", views.receive_code, name="receive_code"),
    path("share/<str:token>/", views.share_public, name="share_public"),
    path("share/<str:token>/download/", views.share_download, name="share_download"),
    path("share/<str:token>/preview/", views.share_preview, name="share_preview"),

    path("manage/", views.admin_dashboard, name="admin_dashboard"),
    path("manage/users/", views.admin_users, name="admin_users"),
    path("manage/users/<int:user_id>/toggle/", views.admin_user_toggle, name="admin_user_toggle"),
    path("manage/users/<int:user_id>/delete/", views.admin_user_delete, name="admin_user_delete"),
]
