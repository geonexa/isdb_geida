"""Celery task for Toolbox runs: the same queue as analyses, or "heavy" for tools that may run long."""
from celery import shared_task
from celery.exceptions import SoftTimeLimitExceeded
from celery.signals import task_failure
from django.utils import timezone

from .catalog import HEAVY_TOOLS
from .models import ToolRun
from .runner import execute


@shared_task(bind=True, name="toolbox.run_tool")
def run_tool(self, run_id):
    if not ToolRun.objects.filter(pk=run_id, status="queued").update(status="running"):
        return  # deleted, or taken by another worker
    run = ToolRun.objects.select_related("project", "project__area").get(pk=run_id)
    try:
        execute(run)
    except SoftTimeLimitExceeded:
        ToolRun.objects.filter(pk=run_id).update(status="failed", finished=timezone.now(),
                                                 error="The tool took too long and was stopped. Try a smaller input.")


@task_failure.connect(sender=run_tool)
def run_lost(args=None, **_):
    """The worker process was killed during a run, usually for using too much memory (MemoryMax in deploy/systemd)."""
    if args:
        ToolRun.objects.filter(pk=args[0], status="running").update(
            status="failed", finished=timezone.now(),
            error="The run was stopped by the server, probably because it needed too much memory. Try fewer or simpler "
                  "polygons, or without median and percentiles.")


def enqueue(run):
    try:
        run_tool.apply_async((run.pk,), queue="heavy" if run.tool in HEAVY_TOOLS else None)
        return None
    except Exception as exc:  # broker down / not configured
        ToolRun.objects.filter(pk=run.pk, status="queued").update(
            status="failed", finished=timezone.now(),
            error="The processing queue isn't reachable (is Redis running?). Start it and run the tool again.")
        return str(exc)
