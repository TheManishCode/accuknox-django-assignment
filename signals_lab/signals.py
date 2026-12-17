"""Receivers that record what a save looks like from inside a signal.

Each receiver writes to the in-process recorder (see recorder.py) instead of
doing something visible like sending mail, so the tests can assert on exactly
what the receiver observed: which thread it ran in, whether a transaction was
open, whether the row it was told about was already visible to a query, and
whether the instance already had a primary key.
"""

from __future__ import annotations

from django.db import connection, transaction
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import Widget
from .recorder import recorder


def _row_visible(name: str) -> bool:
    """Is a row with this name queryable on the current connection?"""
    return Widget.objects.filter(name=name).exists()


@receiver(pre_save, sender=Widget, dispatch_uid="signals_lab.pre_save_probe")
def record_pre_save(sender, instance: Widget, **kwargs) -> None:
    recorder.record(
        kind="pre_save",
        widget_name=instance.name,
        widget_pk=instance.pk,
        in_atomic_block=connection.in_atomic_block,
        row_visible=_row_visible(instance.name),
    )


@receiver(post_save, sender=Widget, dispatch_uid="signals_lab.post_save_probe")
def record_post_save(sender, instance: Widget, created: bool, **kwargs) -> None:
    recorder.record(
        kind="post_save",
        widget_name=instance.name,
        widget_pk=instance.pk,
        created=created,
        in_atomic_block=connection.in_atomic_block,
        row_visible=_row_visible(instance.name),
    )


@receiver(post_save, sender=Widget, dispatch_uid="signals_lab.after_commit_probe")
def schedule_after_commit(sender, instance: Widget, created: bool, **kwargs) -> None:
    """A side effect that must not happen if the transaction rolls back.

    This is the pattern the Django docs recommend for anything that leaves the
    database (mail, webhooks, cache writes): defer it with transaction.on_commit
    instead of doing it in the receiver itself.
    """
    name = instance.name
    transaction.on_commit(
        lambda: recorder.record(kind="on_commit", widget_name=name)
    )
