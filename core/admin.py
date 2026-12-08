from django.contrib import admin
from .models import (SubscriptionPlan, UserProfile, UserSubscription, Folder,
                     StoredFile, SharedLink, DownloadHistory, Tutorial, ActivityLog)

admin.site.site_header = "Nimbus Administration"
for model in (SubscriptionPlan, UserProfile, UserSubscription, Folder, StoredFile,
              SharedLink, DownloadHistory, Tutorial, ActivityLog):
    admin.site.register(model)
