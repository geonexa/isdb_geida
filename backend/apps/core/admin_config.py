"""Kept apart from apps.py: Django would otherwise find two configurations for apps.core."""
from django.contrib.admin.apps import AdminConfig


class GeidaAdminConfig(AdminConfig):
    default_site = "apps.core.admin_site.GeidaAdminSite"
