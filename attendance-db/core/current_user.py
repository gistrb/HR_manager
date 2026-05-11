import threading

_thread_locals = threading.local()


def set_actor(employee_code: str) -> None:
    _thread_locals.actor_employee_code = employee_code


def get_actor() -> str:
    return getattr(_thread_locals, "actor_employee_code", "system")
