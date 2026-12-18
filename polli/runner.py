"""Keep Blender responsive: run blocking work on threads, apply results on the UI thread.

Blender's API is not thread safe. Requests run in a daemon thread, results go
into a queue, and an application timer drains that queue on the main thread
where creating datablocks and materials is allowed.
"""

import queue
import threading
import traceback

import bpy

_pending = queue.Queue()
_timer_running = False


def _drain():
    while True:
        try:
            callback = _pending.get_nowait()
        except queue.Empty:
            return
        try:
            callback()
        except Exception:
            traceback.print_exc()


def _tick():
    global _timer_running
    _drain()
    if _pending.empty():
        _timer_running = False
        return None
    return 0.15


def _ensure_timer():
    global _timer_running
    if _timer_running:
        return
    _timer_running = True
    bpy.app.timers.register(_tick, first_interval=0.1, persistent=True)


def submit(work, on_done, on_error):
    """Run `work()` on a thread; call `on_done(result)` or `on_error(error)` on the UI thread."""

    def run():
        try:
            result = work()
        except Exception as error:
            _pending.put(lambda error=error: on_error(error))
            return
        _pending.put(lambda result=result: on_done(result))

    threading.Thread(target=run, daemon=True).start()
    _ensure_timer()


def flush():
    """Apply queued results now. Used by tests and by background mode, where timers do not tick."""
    _drain()


def register():
    _ensure_timer()


def unregister():
    global _timer_running
    _timer_running = False
    if bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)
