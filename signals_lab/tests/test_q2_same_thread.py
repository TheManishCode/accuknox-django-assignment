"""Question 2: do Django signals run in the same thread as the caller?

Proof: the receiver records threading.get_ident(). The test saves from the main
thread and from a worker thread, and asserts the receiver's thread id is the
caller's thread id in both cases. Saving from a worker thread is what makes
this a real proof: a receiver that merely ran "in the main thread" would fail
the second test.
"""

import threading

from django.test import TransactionTestCase

from signals_lab.models import Widget
from signals_lab.recorder import recorder


class ReceiversRunInTheCallersThread(TransactionTestCase):
    def setUp(self):
        recorder.clear()

    def test_receiver_runs_in_the_callers_thread_from_the_main_thread(self):
        Widget.objects.create(name="main-thread", price=1)

        self.assertTrue(recorder.events)
        for event in recorder.events:
            self.assertEqual(event["thread_id"], threading.get_ident())

    def test_receiver_runs_in_the_callers_thread_from_a_worker_thread(self):
        seen = {}

        def write_widget():
            seen["caller_thread_id"] = threading.get_ident()
            Widget.objects.create(name="worker-thread", price=1)

        worker = threading.Thread(target=write_widget, name="widget-writer")
        worker.start()
        worker.join()

        caller_thread_id = seen["caller_thread_id"]
        # The save really did happen off the main thread.
        self.assertNotEqual(caller_thread_id, threading.get_ident())
        self.assertTrue(recorder.events)
        for event in recorder.events:
            self.assertEqual(event["thread_id"], caller_thread_id)
