# AccuKnox Django trainee assignment

Three questions about Django signals, each answered by a test that proves the
answer instead of asserting it in prose, plus the iterable `Rectangle` class.
Everything runs on a fresh clone with `python manage.py test`.

Built and tested against **Django 5.2.9 (LTS)** on Python 3.10. Django 6.x needs
Python 3.12+, so 5.2 is the current release line that runs on this baseline.

## The three answers

| # | Question | Answer | Test that proves it |
|---|----------|--------|---------------------|
| 1 | By default, are Django signals synchronous or asynchronous? | Synchronous: the sender waits for every receiver to finish before `send()` (and therefore `save()`) returns. | `signals_lab/tests/test_q1_synchronous.py::SignalsAreSynchronousByDefault::test_save_returns_only_after_the_receiver_finishes` |
| 2 | Do Django signals run in the same thread as the caller? | Yes. A receiver runs in the exact thread that sent the signal, not in a worker. | `signals_lab/tests/test_q2_same_thread.py::ReceiversRunInTheCallersThread::test_receiver_runs_in_the_callers_thread_from_a_worker_thread` |
| 3 | Do Django signals run in the same database transaction as the caller? | Yes. A receiver sees the caller's uncommitted row inside the caller's `atomic()` block, and if the caller rolls back, the receiver's work is rolled back with it. | `signals_lab/tests/test_q3_transaction.py::ReceiversRunInsideTheCallersTransaction::test_receiver_sees_the_uncommitted_row_and_the_rollback_undoes_it` |

### How each proof works

**1. Synchronous.** A receiver is connected that sleeps 200 ms. The test times
`Widget.objects.create(...)`: the call takes at least 200 ms, the receiver's
finish timestamp is earlier than the moment `save()` returned, and no thread was
added while it ran. If dispatch were asynchronous, `save()` would return first
and the receiver would finish later.

**2. Same thread.** Every receiver records `threading.get_ident()`. The test
saves once from the main thread and once from a `threading.Thread` worker. In
both cases the recorded thread id equals the caller's, and in the second case
the test first asserts the caller was *not* the main thread, so a receiver that
happened to run "on the main thread" would fail it.

**3. Same transaction.** The test opens `transaction.atomic()`, saves a row,
then raises to force a rollback. While the receiver ran it recorded
`connection.in_atomic_block == True` and `Widget.objects.filter(...).exists() == True`
for a row the caller had not committed. After the rollback the row is gone from
the database, and the `transaction.on_commit` callback the receiver registered
never ran.

### Documentation these answers rest on

- Signals, receiver dispatch and `send()` / `asend()`:
  <https://docs.djangoproject.com/en/5.2/topics/signals/> — "All of the signal's
  receiver functions are called one at a time, in the order they were
  registered"; `send()` is the synchronous send path, and sync receivers are
  only moved off-thread (`sync_to_async()`) when a signal is sent with
  `asend()`.
- `pre_save` / `post_save`:
  <https://docs.djangoproject.com/en/5.2/ref/signals/#pre-save> and
  <https://docs.djangoproject.com/en/5.2/ref/signals/#post-save>
- `transaction.on_commit`, and what happens to the callbacks on rollback:
  <https://docs.djangoproject.com/en/5.2/topics/db/transactions/#django.db.transaction.on_commit>
  — "Callbacks are called after the open transaction is successfully committed.
  If the transaction is instead rolled back ..., the callback will be discarded,
  and never called."
- `bulk_create()` and `QuerySet.update()` skipping signals:
  <https://docs.djangoproject.com/en/5.2/ref/models/querysets/#bulk-create> and
  <https://docs.djangoproject.com/en/5.2/ref/models/querysets/#update>

## Follow-ups worth knowing

- **`pre_save` vs `post_save`.** `pre_save` fires before the INSERT/UPDATE: on a
  create the instance has no primary key and the row is not queryable yet.
  `post_save` fires after: the primary key is set and the row is queryable.
  Proved in `signals_lab/tests/test_follow_ups.py::PreSaveAndPostSaveTiming`.
- **`transaction.on_commit`.** Doing external work (mail, webhooks, cache) in a
  receiver is a bug when the transaction can roll back; register it with
  `on_commit` instead. With no open transaction the callback runs immediately.
  Proved in `test_q3_transaction.py`.
- **Bulk operations skip signals.** `bulk_create()` and `QuerySet.update()` work
  at the SQL level: no `save()`, no `pre_save`/`post_save`. Neither does
  `bulk_update()`. Proved in `test_follow_ups.py::BulkOperationsSkipSignals`.
- **One practical consequence.** Because the receiver runs inside the caller's
  transaction, an exception raised inside a receiver also rolls back the
  caller's write — which is why `send()` propagates receiver exceptions while
  `send_robust()` logs them and lets the remaining receivers run.

## Rectangle

`rectangle/rectangle.py`:

```python
>>> list(Rectangle(5, 3))
[{'length': 5}, {'width': 3}]
```

It validates both sides on construction: a non-`int` (including `bool`) raises
`TypeError`, and zero or a negative number raises `ValueError`. The sides are
read-only properties and the object can be iterated repeatedly. Tests:
`rectangle/tests/test_rectangle.py`.

## Running it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python manage.py test        # Django's own runner
pytest -q                    # same suite through pytest-django
```

`make install` and `make test` do the same two steps if you prefer make. The
tests are `TestCase` / `TransactionTestCase` subclasses, so both runners work
without any pytest-only glue. The transaction tests use
`TransactionTestCase` because `TestCase` wraps each test in an `atomic()` block,
which would hide the commit and rollback boundaries being demonstrated.

No database setup is needed: settings use sqlite, and the test runner creates
its own database. `python manage.py migrate` creates a local `db.sqlite3` if you
want one.

## Layout

```
config/                     project settings (sqlite, one app, no extra services)
signals_lab/
  models.py                 Widget, the model whose save() is observed
  signals.py                receivers: pre_save, post_save, and an on_commit deferral
  recorder.py               in-process log of what each receiver observed
  tests/
    test_q1_synchronous.py
    test_q2_same_thread.py
    test_q3_transaction.py
    test_follow_ups.py      pre/post timing, bulk_create, queryset.update, on_commit
rectangle/
  rectangle.py
  tests/test_rectangle.py
```

The receivers record into an in-process list rather than a database table on
purpose: one proof rolls the transaction back, and anything a receiver writes to
the database inside that transaction disappears with it. Keeping the
observations in memory lets a test compare what the receiver saw *during* the
save with what the database holds *after* the rollback.
