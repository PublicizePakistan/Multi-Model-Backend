"""app/workers/email_tasks.py — Celery email tasks"""
try:
    from celery import Celery
    celery_app = Celery("ai_platform")

    @celery_app.task(name="send_email", bind=True, max_retries=3)
    def send_email(self, to: str, subject: str, body: str):
        """Send email asynchronously. Retries 3 times on failure."""
        try:
            # TODO: wire to SendGrid provider in Phase 13
            print(f"[EMAIL] To: {to} | Subject: {subject}")
        except Exception as exc:
            self.retry(exc=exc, countdown=60)

except ImportError:
    # Celery not installed yet during early dev
    class _FakeTask:
        def delay(self, *a, **kw): pass

    class _FakeCelery:
        def task(self, *a, **kw):
            def decorator(fn): return _FakeTask()
            return decorator

    send_email = _FakeTask()
