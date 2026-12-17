"""Question 3: do Django signals run in the same database transaction as the
caller?

Proof: open an outer atomic block, save a row, force a rollback. The receiver
saw the row as visible and saw an open transaction while it ran, yet after the
rollback the row is gone and the transaction.on_commit callback the receiver
registered never ran. A receiver that ran in its own transaction would have
seen no uncommitted row (or would have committed one that survived).
"""

from django.db import transaction
from django.test import TestCase, TransactionTestCase

from signals_lab.models import Widget
from signals_lab.recorder import recorder


class ReceiversRunInsideTheCallersTransaction(TransactionTestCase):
    def setUp(self):
        recorder.clear()

    def test_receiver_sees_the_uncommitted_row_and_the_rollback_undoes_it(self):
        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                Widget.objects.create(name="rolled-back", price=10)
                raise RuntimeError("force rollback")

        post_save_events = recorder.of_kind("post_save")
        self.assertEqual(len(post_save_events), 1)
        # The receiver ran with the caller's transaction still open ...
        self.assertTrue(post_save_events[0]["in_atomic_block"])
        # ... and could already read the row the caller had not committed.
        self.assertTrue(post_save_events[0]["row_visible"])

        # The rollback removed the row the receiver had been told about.
        self.assertFalse(Widget.objects.filter(name="rolled-back").exists())
        # And the after-commit work the receiver queued was discarded.
        self.assertEqual(recorder.of_kind("on_commit"), [])

    def test_outside_a_transaction_the_receiver_still_sees_the_row(self):
        Widget.objects.create(name="autocommit", price=1)

        post_save_events = recorder.of_kind("post_save")
        self.assertEqual(len(post_save_events), 1)
        self.assertFalse(post_save_events[0]["in_atomic_block"])
        self.assertTrue(post_save_events[0]["row_visible"])
        # Documented behaviour: on_commit() with no open transaction runs the
        # callback immediately.
        self.assertEqual(len(recorder.of_kind("on_commit")), 1)


class AfterCommitCallbacks(TestCase):
    """The same on_commit question, on TestCase so captureOnCommitCallbacks is
    available (it lives on TestCase, not TransactionTestCase)."""

    def setUp(self):
        recorder.clear()

    def test_on_commit_callback_is_deferred_past_the_receiver_and_then_runs(self):
        with self.captureOnCommitCallbacks(execute=False) as callbacks:
            with transaction.atomic():
                Widget.objects.create(name="committed", price=5)

        # The receiver already ran; the callback it queued has not.
        self.assertEqual(recorder.kinds().count("post_save"), 1)
        self.assertEqual(recorder.of_kind("on_commit"), [])
        self.assertEqual(len(callbacks), 1)

        callbacks[0]()
        self.assertEqual(len(recorder.of_kind("on_commit")), 1)
