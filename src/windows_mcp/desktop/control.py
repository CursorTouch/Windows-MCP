"""Desktop ownership; hooks fail open on stale heartbeats without waiting for locks."""

from __future__ import annotations

import ctypes
import math
import queue
import threading
import time
from typing import Callable
from windows_mcp.desktop.control_context import (
    current_token,
    current_steps,
    current_request_closed,
    get_step_count,
)
from windows_mcp.desktop.control_ledger import InputLedger
from windows_mcp.desktop import control_hooks
from windows_mcp.desktop.control_worker import run_control_worker
from windows_mcp.desktop.control_win32 import (
    _MouseHookData as _MouseHookData,  # Keep hook test helpers on this module.
    _KeyHookData as _KeyHookData,
    _user32,
    _key,
    _interactive_desktop,
    run_input_monitor,
    wake_pump,
)

# The hand leaving the mouse right after clicking Allow must not take the desktop back.
_CONSENT_GRACE_SECONDS = 1.0


def describe_failure(exc: BaseException) -> str:
    """Return ``Type: message`` for the innermost cause of *exc*."""
    # Must never raise: it runs inside fail-open handlers.
    try:
        seen: set[int] = {id(exc)}
        root = exc
        while root.__cause__ is not None and id(root.__cause__) not in seen:
            root = root.__cause__
            seen.add(id(root))
        name = type(root).__name__
        try:
            text = str(root).strip()
        except Exception:
            text = ""
        return f"{name}: {text}" if text else name
    except Exception:
        return "unknown failure"


class ControlBlocked(RuntimeError):
    def __init__(self, code: str, status: dict):
        self.code = code
        self.status = status
        super().__init__(f"{code}: {status['state']}")


class ControlCoordinator:
    def __init__(self, mouse_takeover_units: int = 500, mouse_takeover_pixels: int = 500):
        self.mouse_takeover_units = mouse_takeover_units
        self.mouse_takeover_pixels = mouse_takeover_pixels  # Legacy config; no pixel fallback.
        # Set once by the server lifespan before any tools or hooks start.
        self.enabled = True
        self.idle_timeout_seconds = 10.0
        self.call_lease_timeout_seconds = 30.0
        self.policy = "relaxed"
        self.consent_countdown_seconds = 10
        self._lock = threading.Lock()
        # Granted by the consent prompt; revoked whenever the person takes the desktop.
        self._consented = False
        # Refused, ignored while working, or took the desktop back: do not ask again until idle.
        self._declined = False
        self._consent_started = 0.0
        # Physical input stamped before this moment is not user activity: inf
        # while the prompt is open, then the moment the person allowed control.
        self._input_floor = 0.0
        self._state = "unavailable"
        self._generation = 0
        self._active_calls = 0
        self._active_call_since: float | None = None
        self._last_user = 0.0
        self._last_physical_event = 0.0  # Written before hook events enter the queue.
        self._last_point: tuple[int, int] | None = None  # Cursor baseline for activity.
        self._last_move = 0.0
        self._motion_since = 0.0
        self._raw_distance = 0.0
        self._raw_device: int | None = None
        self._listeners: list[Callable[[dict], None]] = []
        # Installed only for the lifetime of the server's visual indicator.
        self.reconcile_indicator_hide: Callable[[int], None] | None = None
        self.retry_indicator_hide: Callable[[dict], None] | None = None
        self.input_ledger = InputLedger()
        self._health_probe: Callable[[], bool] | None = None
        self._begin_notification = threading.local()
        self._visual_armed = False
        self._visual_paused = False
        self._visual_event_stamp = 0.0
        self._events: queue.Queue[tuple] = queue.Queue(maxsize=4096)
        self._stop = threading.Event()
        self._release_requested = threading.Event()
        self._ready = threading.Event()
        self._thread: threading.Thread | None = None
        self._watchdog: threading.Thread | None = None
        self._startup_error: Exception | None = None
        self._thread_beat = 0.0
        # The pump parks in a message wait; its event lets other threads wake it,
        # and an idle pump proves liveness by answering the worker's ping.
        self._pump_event = None
        self._pump_idle = False
        self._pump_ping_at = 0.0
        self._suppress = False  # Atomic snapshot read by the hook callbacks.
        self._deadline = 0.0
        self._emergency = False
        # Why the last fail-open happened, reported while the state is unavailable.
        self._fail_reason: str | None = None
        self._fast_takeover = False
        self._fast_pending = False
        self._rotating = False
        self._pressed: set[int] = set()
        self._mouse_down: set[int] = set()
        self._delivered_keys: set[int] = set()
        self._delivered_mouse: set[int] = set()
        self._quarantine: set[int] = set()
        self._mouse_hook = None
        self._key_hook = None
        self._mouse_callback = None
        self._key_callback = None
        self._window_callback = None
        self._rotate = False
        self._fault_token = object()
        self._rehook_completed = None

    def subscribe(self, callback: Callable[[dict], None]) -> None:
        with self._lock:
            self._listeners.append(callback)

    def set_health_probe(self, probe: Callable[[], bool]) -> None:
        """Require the visual indicator to stay alive during AI control."""
        self._health_probe = probe

    def visible_ack_required(self) -> bool:
        """A new or still unarmed MCP lease must wait for visual acknowledgement."""
        return bool(getattr(self._begin_notification, "active", False))

    def _physical_takeover_locked(self) -> bool:
        """Whether physical input after the consent floor occurred while unarmed."""
        last_event = self._last_physical_event
        return last_event != self._visual_event_stamp and last_event >= self._input_floor

    def _arming_blocked_locked(self) -> bool:
        # Hooks clear the held sets before forwarding an up. Wait until a
        # previously delivered down has also had its release forwarded.
        return bool(
            self._stop.is_set()
            or self._emergency
            or self._fast_takeover
            or self._fast_pending
            or self._pressed
            or self._mouse_down
            or self._delivered_keys
            or self._delivered_mouse
            or self._physical_takeover_locked()
        )

    def _arm_visible_locked(self, generation: int) -> None:
        if self._state != "ai" or self._generation != generation or self._visual_paused:
            return
        if self._arming_blocked_locked():
            return
        self.input_ledger.enable()
        self._visual_armed = True
        self._deadline = time.monotonic() + 1.0
        self._suppress = True
        # Hooks do not take our lock. Recheck after publishing suppression.
        if self._arming_blocked_locked():
            self._suppress = False
            self._visual_armed = False
            self.input_ledger.block_new()
        else:
            # The worker may be parked on an idle-state timeout; the new
            # suppression deadline needs its quarter-second refresh now.
            self._release_requested.set()

    def arm_visible(self, generation: int) -> None:
        """Suppress physical input only after the AI indicator is visible."""
        with self._lock:
            self._arm_visible_locked(generation)

    def pause_for_capture(self) -> int | None:
        """Release physical input before an AI indicator is hidden for capture."""
        with self._lock:
            if self._state != "ai" or not self._visual_armed:
                return None
            self._visual_event_stamp = self._last_physical_event
            self._suppress = False
            self._visual_armed = False
            self._visual_paused = True
            self.input_ledger.block_new()
            return self._generation

    def resume_after_capture(self, generation: int | None, *, restored: bool) -> None:
        """Re-arm only after the indicator is restored and no user event occurred."""
        if generation is None:
            return
        if not restored or (self._health_probe is not None and not self._health_probe()):
            self._fail_open()
            return
        try:
            with self._lock:
                if generation == self._generation:
                    self._visual_paused = False
                self._arm_visible_locked(generation)
        except RuntimeError as exc:
            # A remaining ledger hold can prevent re-arming. Make the lease
            # visibly unavailable and let fail-open recovery release the hold.
            self._fail_open(reason=describe_failure(exc))

    def _snapshot_locked(self, now: float) -> dict:
        state = (
            "disabled"
            if not self.enabled
            else "unavailable"
            if self._emergency or self._stop.is_set() or self._state == "unavailable"
            else "user"
            if self._fast_takeover
            else "takeover_pending"
            if self._fast_pending and self._state == "ai"
            else self._state
        )
        last_input = max(self._last_user, self._last_physical_event)
        wait = max(0.0, last_input + self.idle_timeout_seconds - now) if state == "user" else 0.0
        return {
            "state": state,
            "generation": self._generation,
            "wait_seconds": wait,
            "enabled": self.enabled,
            "policy": self.policy,
            "idle_timeout_seconds": self.idle_timeout_seconds,
            **(
                {"reason": self._fail_reason}
                if state == "unavailable" and self._fail_reason
                else {}
            ),
        }

    def newer_indicator_recovered(self, failed_generation: int) -> bool:
        """Only an acknowledged, still healthy newer lease supersedes a visual fault."""
        with self._lock:
            generation = self._generation
            probe = self._health_probe
            if generation <= failed_generation or not self._visual_armed or probe is None:
                return False
        # Never call the renderer under the ownership lock. The lease may
        # change during the probe, so validate it again before ignoring a fault.
        try:
            if not probe():
                return False
        except Exception:
            return False
        with self._lock:
            return (
                generation == self._generation
                and self._visual_armed
                and not self._visual_paused
                and self._snapshot_locked(time.monotonic())["state"] == "ai"
            )

    def indicator_snapshot(self) -> dict:
        """Read ownership without advancing timers or queuing more indicator updates."""
        with self._lock:
            return self._snapshot_locked(time.monotonic())

    def status(self) -> dict:
        if not self.enabled:
            # A read must not tick ownership or release holds between MCP calls.
            return self._snapshot_locked(time.monotonic())
        if self._emergency:
            self._mark_unavailable()
        now = time.monotonic()
        with self._lock:
            changed = self._set_locked("unavailable") if self._emergency else self._tick_locked(now)
            result = self._snapshot_locked(now)
        if changed:
            self._notify(result)
        return result

    def _notify(self, result: dict) -> None:
        if result["state"] != "ai":
            # Serialize hold cleanup against a new lease, before any listener
            # can wait on a visual effect or an MCP transport.
            with self._lock:
                if result["generation"] != self._generation:
                    return
                try:
                    self.input_ledger.release_all()
                except Exception:
                    self._fail_open()
                    self._set_locked("unavailable")
                    result = self._snapshot_locked(time.monotonic())
        for listener in tuple(self._listeners):
            try:
                listener(result)
            except Exception:
                pass  # A disconnected MCP session must not hold desktop control.

    def _set_locked(self, state: str) -> bool:
        if state == self._state:
            return False
        previous, self._state = self._state, state
        if state != "ai":
            self.input_ledger.block_new()
        if state in ("user", "unavailable"):
            self._consented = False
        if state == "ready":
            self._declined = False
        elif state == "user" and previous == "ai":
            self._declined = True
        self._generation += 1
        self._visual_armed = state == "ai" and self._health_probe is None
        self._visual_paused = False
        self._visual_event_stamp = self._last_physical_event
        self._raw_distance = 0.0
        self._raw_device = None
        if state == "ai":
            self._motion_since = time.monotonic()
        if state != "takeover_pending":
            self._fast_pending = False
        suppress = self._visual_armed and not self._emergency
        if self._stop.is_set():
            suppress = False
            self.input_ledger.block_new()
        # Hooks read _suppress, then _deadline, without our lock. Publish a new deadline
        # first and leave the old one when suppression ends: resetting it would look like
        # an expired deadline to a hook that has just read _suppress as True.
        if suppress:
            self._deadline = time.monotonic() + 1.0
        self._suppress = suppress
        # Each state has its own worker cadence: re-plan the worker's wait now.
        self._release_requested.set()
        return True

    def _tick_locked(self, now: float) -> bool:
        # Zero means no input has been observed, even with a timeout longer than uptime.
        stamp = self._last_physical_event
        recent = (
            stamp > 0 and stamp >= self._input_floor and now - stamp < self.idle_timeout_seconds
        )
        if self._state == "ready" and recent:
            self._last_user = self._last_physical_event
            return self._set_locked("user")
        if self._state == "ai" and not self._visual_armed and self._physical_takeover_locked():
            self._last_user = now
            return self._set_locked("user")
        if (
            self._state == "user"
            and not self._pressed
            and not self._mouse_down
            and now - max(self._last_user, self._last_physical_event) >= self.idle_timeout_seconds
        ):
            return self._set_locked("ready")
        if (
            self._state == "ai"
            and self._active_calls > 0
            and self._active_call_since is not None
            and self.call_lease_timeout_seconds > 0
            and now - self._active_call_since >= self.call_lease_timeout_seconds
        ):
            # Time-bound the input suppression lease when an in-flight call stalls.
            return self._set_locked("ready")
        # Otherwise AI control ends on release(), a user takeover, or shutdown.
        return False

    def would_ask(self) -> bool:
        """Whether a call while the person uses the desktop should ask instead of failing."""
        return self.consent_countdown_seconds > 0 and not self._declined

    def open_consent(self) -> bool:
        """Start a consent prompt if this call would begin a new AI control period."""
        if self.status()["state"] not in ("ready", "user"):
            return False  # Within a lease, or blocked anyway by begin_call.
        with self._lock:
            if (
                self._consented
                or self._declined
                or self.consent_countdown_seconds <= 0
                or self._state not in ("ready", "user")
            ):
                return False
            # Moving the mouse to the prompt must not count as taking the desktop.
            self._input_floor = math.inf
            self._consent_started = time.monotonic()
            return True

    def close_consent(self, answer: str) -> None:
        """Apply allow, deny, timeout or error; an ignored prompt with input denies."""
        now = time.monotonic()
        changed = False
        with self._lock:
            touched = self._last_physical_event > self._consent_started
            granted = answer == "allow" or (answer == "timeout" and not touched)
            # Input that answered the prompt, or follows a click on Allow within the grace,
            # is not a takeover. Input after an unattended countdown still is.
            if not granted:
                self._input_floor = 0.0
            elif answer == "allow":
                self._input_floor = now + _CONSENT_GRACE_SECONDS
            else:
                self._input_floor = now
            if granted and self._state == "user":
                changed = self._set_locked("ready")  # The person at the desk handed it over.
            elif touched and not granted and self._state == "ready":
                self._last_user = now
                changed = self._set_locked("user")
            self._consented = granted
            self._declined = touched and not granted
            result = self._snapshot_locked(now)
        if changed:
            self._notify(result)

    def begin_call(self, name: str) -> int:
        if self._emergency:
            self._mark_unavailable()
        now = time.monotonic()
        blocked: tuple[str, dict] | None = None
        with self._lock:
            # Hooks can deliver input while enable() waits for the ledger lock.
            baseline = self._last_physical_event
            changed = self._set_locked("unavailable") if self._emergency else self._tick_locked(now)
            if self._pressed or self._mouse_down:
                blocked = ("PHYSICAL_INPUT_HELD", self._snapshot_locked(now))
            elif (
                self._stop.is_set()
                or self._emergency
                or self._fast_takeover
                or self._fast_pending
                or self._rotating
                or self._visual_paused
                or self._state not in ("ready", "ai")
            ):
                status = self._snapshot_locked(now)
                code = {"user": "USER_CONTROL", "takeover_pending": "TAKEOVER_PENDING"}.get(
                    status["state"], "CONTROL_UNAVAILABLE"
                )
                blocked = (code, status)
            if blocked is None:
                try:
                    self.input_ledger.enable()  # Any failed release keeps the lease closed.
                except RuntimeError:
                    self._fail_open()
                    changed = self._set_locked("unavailable") or changed
                    blocked = ("CONTROL_UNAVAILABLE", self._snapshot_locked(now))
            if blocked is None and (
                self._stop.is_set() or self._emergency or self._fast_takeover or self._fast_pending
            ):
                self.input_ledger.block_new()
                blocked = ("CONTROL_UNAVAILABLE", self._snapshot_locked(now))
            if blocked is None:
                if self._set_locked("ai"):
                    self._visual_event_stamp = baseline
                    changed = True
                self._active_calls += 1
                if self._active_call_since is None:
                    self._active_call_since = now
                token = self._generation
                result = self._snapshot_locked(now)
                needs_arm = changed or (self._health_probe is not None and not self._visual_armed)
        if blocked is not None:
            if changed:
                self._notify(blocked[1])
            raise ControlBlocked(blocked[0], blocked[1])
        if needs_arm:
            self._begin_notification.active = True
            try:
                self._notify(result)
            finally:
                self._begin_notification.active = False
        return token

    def checkpoint(self, token: int) -> None:
        with self._lock:
            request_closed = current_request_closed.get()
            if (
                (request_closed is not None and request_closed.is_set())
                or self._stop.is_set()
                or self._state != "ai"
                or self._generation != token
                or self._fast_takeover
                or self._fast_pending
                or self._rotating
                or self._emergency
                or not self._suppress
            ):
                status = self._snapshot_locked(time.monotonic())
                status["executed_steps"] = get_step_count()
                raise ControlBlocked("CONTROL_PREEMPTED", status)

    def checkpoint_current(self) -> None:
        """Validate each desktop input step inside a guarded MCP call."""
        token = current_token.get()
        if token is not None:
            self.checkpoint(token)

    def record_step_current(self) -> None:
        counter = current_steps.get()
        if current_token.get() is not None and counter is not None:
            counter.value += 1

    def physical_key_down(self, vk: int) -> bool:
        # A swallowed physical down did not reach the app, so the AI must
        # release its own injected down when its tool is preempted. Hook
        # callbacks mutate this set concurrently: use atomic membership checks
        # rather than iterating it while resolving left/right modifiers.
        normalized = _key(vk)
        aliases = {
            0x10: (0x10, 0xA0, 0xA1),
            0x11: (0x11, 0xA2, 0xA3),
            0x12: (0x12, 0xA4, 0xA5),
        }
        return any(key in self._delivered_keys for key in aliases.get(normalized, (vk,)))

    def physical_mouse_down(self, button: str) -> bool:
        return {"left": 1, "right": 2, "middle": 3}[button] in self._delivered_mouse

    def end_call(self, token: int) -> None:
        with self._lock:
            self._active_calls = max(0, self._active_calls - 1)
            if self._active_calls == 0:
                self._active_call_since = None

    def release(self) -> dict:
        """End AI control at the agent's request; a running call stops at its next checkpoint."""
        now = time.monotonic()
        with self._lock:
            changed = self._state == "ai" and self._set_locked("ready")
            result = self._snapshot_locked(now)
        if changed:
            self._notify(result)
        elif result["state"] in ("ready", "user", "unavailable"):
            # An explicit release can repair a lost hide without replaying input
            # cleanup or broadcasting a state transition that never happened.
            retry = self.retry_indicator_hide
            if retry is not None:
                retry(result)
        return result

    def start(self) -> None:
        if not self.enabled:
            self.input_ledger.enable()
            return  # No physical input monitor, watchdog, or ownership notifications.
        if self._thread and self._thread.is_alive():
            if self._stop.is_set():
                raise RuntimeError("Previous physical input monitor has not stopped")
            return
        self._stop.clear()
        self._fault_token = object()
        self._rehook_completed = None
        self._release_requested.clear()
        self._ready.clear()
        self._startup_error = None
        self._emergency = False
        self._fail_reason = None
        self._fast_takeover = False
        self._fast_pending = False
        self._rotating = False
        if not _interactive_desktop():
            # A locked or disconnected session must not fail the whole server (#710):
            # start unavailable and let the watchdog bring the monitor up when the
            # desktop is back, without a restart.
            self._start_unavailable()
            return
        self.input_ledger.release_all()
        self.input_ledger.enable()
        self._start_monitor()
        self._start_watchdog()
        with self._lock:
            now = time.monotonic()
            # A new server must not impose a cooldown without physical input.
            elapsed = now - self._last_physical_event
            recent_input = self._last_physical_event > 0 and elapsed < self.idle_timeout_seconds
            if recent_input:
                self._last_user = self._last_physical_event
            self._set_locked("user" if recent_input else "ready")
            result = self._snapshot_locked(now)
        self._notify(result)

    def _start_monitor(self) -> None:
        """Start the raw-input thread and wait until its hooks are installed."""
        self._ready.clear()
        self._startup_error = None
        self._thread = threading.Thread(target=self._run, name="windows-mcp-input", daemon=True)
        self._thread.start()
        if not self._ready.wait(3.0) or self._startup_error:
            self._thread.join(timeout=2.0)
            raise RuntimeError("Physical input monitor could not start") from self._startup_error

    def _start_watchdog(self) -> None:
        self._watchdog = threading.Thread(
            target=self._watch, name="windows-mcp-input-watch", daemon=True
        )
        self._watchdog.start()

    def _start_unavailable(self) -> None:
        """Run with control unavailable while there is no input desktop (#710).

        Everything that does not need physical input keeps working: the MCP tools,
        the watchdog, and ownership status. A gated call refuses with this reason,
        exactly as it does when the desktop disappears after startup.
        """
        self._fail_reason = "No active interactive desktop for physical input control"
        self._emergency = True
        self.input_ledger.block_new()
        # Set the state before starting the watchdog: if the desktop comes back
        # while it starts, the worker must not have its recovery overwritten by
        # this write. (#710)
        with self._lock:
            changed = self._set_locked("unavailable")
            result = self._snapshot_locked(time.monotonic())
        self._start_watchdog()
        if changed:
            self._notify(result)

    def _ensure_monitor(self) -> bool:
        """Start the input monitor once a desktop exists again. Never raises."""
        if self._thread is not None and self._thread.is_alive():
            return True
        try:
            self._start_monitor()
        except RuntimeError:
            self._fail_reason = "Physical input monitor could not start"
            self._emergency = True
            return False
        # The hooks are installed, so recovery may reopen the lease on the next
        # healthy pass without waiting for a periodic rotation.
        self._rehook_completed = self._fault_token
        self._release_requested.set()
        return True

    def stop(self) -> None:
        if not self.enabled:
            self.input_ledger.block_new()
            self.input_ledger.release_all()
            return
        self._stop.set()  # Publish shutdown before revoking input permissions.
        self._suppress = False
        self.input_ledger.block_new()
        self._release_requested.set()  # Wake the watchdog before joining it.
        self._wake_pump()  # The pump may be parked until its next hook rotation.
        # Join the watchdog first: it may be in the middle of starting the
        # monitor thread, and joining an unstarted thread raises and skips the
        # rest of the clean-up. (#710)
        if self._watchdog:
            self._watchdog.join(timeout=1.0)
        if self._thread:
            self._thread.join(timeout=2.0)
        with self._lock:
            changed = self._set_locked("unavailable")
            result = self._snapshot_locked(time.monotonic())
        try:
            self.input_ledger.release_all()
        finally:
            if changed:
                self._notify(result)
        if (self._thread and self._thread.is_alive()) or (
            self._watchdog and self._watchdog.is_alive()
        ):
            raise RuntimeError("Physical input monitor did not stop cleanly")
        self._events = queue.Queue(maxsize=4096)
        self._pressed.clear()
        self._mouse_down.clear()
        self._delivered_keys.clear()
        self._delivered_mouse.clear()
        self._quarantine.clear()
        self._thread = self._watchdog = None

    def fail_open_with_reason(self, reason: str | None) -> None:
        """Fail open and remember *reason* for the unavailable status."""
        self._fail_open(reason=reason)

    def _fail_open(self, reason: str | None = None) -> None:
        if reason:
            self._fail_reason = reason
        self._fault_token = object()  # Invalidate any older successful hook installation.
        self._emergency = True  # Publish the fault before revoking input permissions.
        self._suppress = False
        self._deadline = 0.0
        self.input_ledger.block_new()  # Atomic flag; hooks must never wait for AI injection.
        self._rotate = True
        self._wake_pump()  # Reinstall hooks now, not at the next rotation.
        # Hook callbacks must not wait on SendInput or the ledger lock. Wake
        # the existing watchdog to clear AI holds immediately off-hook.
        self._release_requested.set()

    def _mark_unavailable(self) -> None:
        # Clear injected holds before any visual or MCP listener can delay us.
        self.input_ledger.block_new()
        try:
            self.input_ledger.release_all()
        except Exception:
            pass  # Keep failed holds for the next watchdog/recovery attempt.
        if not self._lock.acquire(blocking=False):
            return
        try:
            changed = self._set_locked("unavailable")
            result = self._snapshot_locked(time.monotonic())
            reconcile = self.reconcile_indicator_hide
        finally:
            self._lock.release()
        if changed:
            self._notify(result)
        elif reconcile is not None:
            # Failed monitor restarts can skip every periodic tick. Retry only
            # the visual cleanup, outside the ownership lock, on that path too.
            reconcile(result["generation"])

    def _recover_after_rehook(
        self, fault=None, *, healthy: bool | None = None, sampled_at: float | None = None
    ) -> None:
        """Reopen the lease only after hooks, display and held inputs are safe."""
        if healthy is not None and sampled_at is None:
            return  # A caller-supplied health result must include its observation time.
        fault = self._fault_token if fault is None else fault

        def current():
            if fault is not self._fault_token or self._stop.is_set():
                return False
            return sampled_at is None or time.monotonic() - sampled_at < 0.25

        if not self._emergency or not current():
            return
        try:
            self.input_ledger.release_all()
            if self.input_ledger.pending():
                return
            # Production supplies its freshly throttled health result. Direct
            # callers must obtain their own proof, never reuse a cached result.
            if healthy is None:
                healthy = (
                    self._health_probe is None or self._health_probe()
                ) and _interactive_desktop()
                sampled_at = time.monotonic()
            if not healthy:
                return
            with self._lock:
                if not current():
                    return
                self.input_ledger.enable()
                if not current():
                    self.input_ledger.block_new()
                    return
                self._emergency = False
                self._fail_reason = None
                self._fast_takeover = False
                self._fast_pending = False
                self._last_user = time.monotonic()
                changed = self._set_locked("user")
                if not current():
                    self._emergency = True
                    self._set_locked("unavailable")
                    self.input_ledger.block_new()
                    return
                result = self._snapshot_locked(self._last_user)
        except Exception:
            return  # A failed release or health check keeps control unavailable.
        if changed:
            self._notify(result)

    def _wake_pump(self) -> None:
        """End the hook pump's current wait; never blocks, safe in hook callbacks."""
        try:
            wake_pump(self._pump_event)
        except Exception:
            pass  # Called from fail-open paths, which must never raise.

    def _queue(self, event: tuple) -> None:
        try:
            self._events.put_nowait(event)
            self._release_requested.set()  # Wake coordination without blocking the hook pump.
        except queue.Full:
            self._fail_open()

    def _physical_mouse(self, code, wparam, lparam):
        return control_hooks.physical_mouse(self, code, wparam, lparam)

    def _physical_key(self, code, wparam, lparam):
        return control_hooks.physical_key(self, code, wparam, lparam)

    def _raw_input(self, lparam) -> None:
        control_hooks.raw_input(self, lparam)

    def _handle(self, event: tuple) -> None:
        now = time.monotonic()
        with self._lock:
            if self._emergency:
                changed = self._set_locked("unavailable")
            else:
                changed = self._tick_locked(now)
                kind = event[0]
                # Queued events carry no stamp; if the newest input predates the
                # consent floor, so does every event still waiting in the queue.
                user_input = (
                    kind in ("key", "point", "raw")
                    and self._last_physical_event >= self._input_floor
                )
                if user_input and self._state == "ai" and not self._visual_armed:
                    # Physical input was delivered while the indicator was not armed.
                    self._last_user = now
                    changed = self._set_locked("user") or changed
                # The tick above may expire the AI lease before this queued
                # takeover is consumed. Always acknowledge its fast-path flag.
                if kind == "hotkey":
                    self._last_user = now
                    changed = self._set_locked("user") or changed
                    self._fast_takeover = False
                elif user_input and self._state in ("ready", "user"):
                    self._last_user = now
                    changed = self._set_locked("user") or changed
                elif kind == "raw" and self._state == "ai":
                    device, dx, dy = event[1:4]
                    stamp = event[4] if len(event) > 4 else now
                    if (dx or dy) and stamp >= max(self._motion_since, self._input_floor):
                        if device != self._raw_device or stamp - self._last_move >= 0.5:
                            self._raw_distance = 0.0
                        self._raw_device = device
                        self._last_move = stamp
                        # Sum path length, not signed displacement. Keep motion
                        # in native device units; hook coordinates include AI
                        # cursor movement and must not contribute a second time.
                        self._raw_distance += math.hypot(dx, dy)
                        if self._raw_distance >= self.mouse_takeover_units:
                            self._last_user = now
                            changed = self._set_locked("user") or changed
            result = self._snapshot_locked(now)
            reconcile = self.reconcile_indicator_hide
        if changed:
            self._notify(result)
        elif (
            event[0] == "tick"
            and reconcile is not None
            and result["state"] in ("ready", "user", "unavailable")
        ):
            # An async hide can be lost even when ownership is already correct.
            # Use the existing watchdog cadence without replaying input cleanup.
            reconcile(result["generation"])

    def _install_hooks(self, instance) -> None:
        mouse = _user32.SetWindowsHookExW(14, self._mouse_callback, instance, 0)
        key = _user32.SetWindowsHookExW(13, self._key_callback, instance, 0)
        if not mouse or not key:
            if mouse:
                _user32.UnhookWindowsHookEx(mouse)
            if key:
                _user32.UnhookWindowsHookEx(key)
            raise ctypes.WinError(ctypes.get_last_error())
        old_mouse, old_key = self._mouse_hook, self._key_hook
        self._mouse_hook, self._key_hook = mouse, key
        for old in (old_mouse, old_key):
            if old:
                _user32.UnhookWindowsHookEx(old)

    def _run(self) -> None:
        # Keep the Win32 message pump alongside its raw-input structures.
        run_input_monitor(self)

    def _watch(self) -> None:
        run_control_worker(self, _interactive_desktop)


_controller = ControlCoordinator()


def get_controller() -> ControlCoordinator:
    return _controller
