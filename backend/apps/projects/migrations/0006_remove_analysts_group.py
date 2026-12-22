from django.db import migrations


def remove(apps, schema_editor):
    apps.get_model("auth", "Group").objects.filter(name="GEIDA analysts").delete()


def restore(apps, schema_editor):
    apps.get_model("auth", "Group").objects.get_or_create(name="GEIDA analysts")


class Migration(migrations.Migration):
    """The Analyst role is gone: it gave nothing beyond User. Its members (if any) are now users."""

    dependencies = [("projects", "0005_project_visibility"), ("auth", "0012_alter_user_first_name_max_length")]
    operations = [migrations.RunPython(remove, restore)]
