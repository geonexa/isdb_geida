"""Files that belong to a database record go when the record goes, however it is deleted (site, admin, cascade)."""
import shutil

from django.db import transaction
from django.db.models.signals import post_delete


def delete_with_record(model, folder):
    """Remove folder(instance) once the deletion of a `model` record is final."""
    def remove(sender, instance, **kwargs):
        path = folder(instance)
        transaction.on_commit(lambda: shutil.rmtree(path, ignore_errors=True))

    post_delete.connect(remove, sender=model, weak=False, dispatch_uid=f"files-{model._meta.label}")
