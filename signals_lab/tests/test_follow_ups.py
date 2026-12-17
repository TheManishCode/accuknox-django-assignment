"""The follow-ups a careful reviewer asks about signals.

- pre_save vs post_save: what does the instance look like at each point?
- bulk_create() and QuerySet.update(): do they fire signals at all?
"""

from django.test import TransactionTestCase

from signals_lab.models import Widget
from signals_lab.recorder import recorder


class PreSaveAndPostSaveTiming(TransactionTestCase):
    def setUp(self):
        recorder.clear()

    def test_pre_save_runs_before_the_insert_and_post_save_after(self):
        widget = Widget.objects.create(name="timing", price=7)

        self.assertEqual(recorder.kinds()[:2], ["pre_save", "post_save"])

        pre_save_event = recorder.of_kind("pre_save")[0]
        post_save_event = recorder.of_kind("post_save")[0]

        # pre_save: no primary key yet, and the row is not in the database.
        self.assertIsNone(pre_save_event["widget_pk"])
        self.assertFalse(pre_save_event["row_visible"])

        # post_save: primary key assigned and the row is queryable.
        self.assertEqual(post_save_event["widget_pk"], widget.pk)
        self.assertTrue(post_save_event["row_visible"])
        self.assertTrue(post_save_event["created"])


class BulkOperationsSkipSignals(TransactionTestCase):
    def setUp(self):
        recorder.clear()

    def test_bulk_create_fires_no_signals(self):
        Widget.objects.bulk_create(
            [Widget(name="bulk-1", price=1), Widget(name="bulk-2", price=2)]
        )

        self.assertEqual(recorder.events, [])
        self.assertEqual(Widget.objects.count(), 2)

    def test_queryset_update_fires_no_signals(self):
        widget = Widget.objects.create(name="update-me", price=1)
        recorder.clear()

        rows = Widget.objects.filter(pk=widget.pk).update(price=99)

        self.assertEqual(rows, 1)
        self.assertEqual(recorder.events, [])
        widget.refresh_from_db()
        self.assertEqual(widget.price, 99)
