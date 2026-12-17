"""Question 1: by default, are Django signals synchronous or asynchronous?

Proof: connect a receiver that blocks for a measurable time. If dispatch were
asynchronous, save() would return before the receiver finished. It does not:
save() returns only after the receiver has run to completion, and the receiver
ran in no new thread.
"""

import threading
import time

from django.db.models.signals import post_save
from django.test import TransactionTestCase

from signals_lab.models import Widget
from signals_lab.recorder import recorder

RECEIVER_DELAY = 0.2


class SignalsAreSynchronousByDefault(TransactionTestCase):
    def setUp(self):
        recorder.clear()

    def test_save_returns_only_after_the_receiver_finishes(self):
        calls = []

        def slow_receiver(sender, instance, **kwargs):
            calls.append(("start", time.perf_counter()))
            time.sleep(RECEIVER_DELAY)
            calls.append(("end", time.perf_counter()))

        post_save.connect(
            slow_receiver, sender=Widget, dispatch_uid="test.slow", weak=False
        )
        self.addCleanup(
            post_save.disconnect,
            slow_receiver,
            sender=Widget,
            dispatch_uid="test.slow",
        )

        threads_before = threading.active_count()
        started = time.perf_counter()
        Widget.objects.create(name="sync-proof", price=10)
        returned = time.perf_counter()

        # The receiver ran exactly once, start to finish.
        self.assertEqual([call[0] for call in calls], ["start", "end"])
        # save() waited for it: the call took at least as long as the receiver.
        self.assertGreaterEqual(returned - started, RECEIVER_DELAY)
        # The receiver finished before save() returned, not after.
        self.assertLessEqual(calls[-1][1], returned)
        # Nothing was handed to another thread.
        self.assertEqual(threading.active_count(), threads_before)

        # The app's own receiver had also already run when save() returned.
        self.assertEqual(recorder.kinds()[0], "pre_save")
        self.assertIn("post_save", recorder.kinds())
        self.assertLessEqual(recorder.of_kind("post_save")[0]["at"], returned)
