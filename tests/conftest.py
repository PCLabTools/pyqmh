"""Shared pytest fixtures for pyqmh tests."""

import pytest
import threading
import gc
from queue import PriorityQueue
from pyqmh import Protocol, Message, Module


# Track all modules created during tests
_module_instances = []
_original_module_init = Module.__init__


def _tracked_module_init(self, address, protocol, *args, **kwargs):
    """Wrapper around Module.__init__ to track instances."""
    _original_module_init(self, address, protocol, *args, **kwargs)
    _module_instances.append(self)


@pytest.fixture
def protocol():
    """Create a fresh Protocol instance for testing."""
    return Protocol(main_address="main")


@pytest.fixture
def message():
    """Create a basic Message instance for testing."""
    return Message(address="test_addr", command="test_cmd")


@pytest.fixture
def response_queue():
    """Create a PriorityQueue for response testing."""
    return PriorityQueue()


@pytest.fixture(autouse=True)
def cleanup_modules(monkeypatch):
    """Autouse fixture to track and clean up modules created during tests."""
    global _module_instances
    _module_instances = []
    
    # Patch Module.__init__ to track instances
    monkeypatch.setattr(Module, '__init__', _tracked_module_init)
    
    yield
    
    # Stop all tracked modules
    for module in _module_instances:
        try:
            if hasattr(module, 'running'):
                module.running = False
            if hasattr(module, 'background_task_running'):
                module.background_task_running = False
        except Exception:
            pass
    
    # Force join all module threads
    for module in _module_instances:
        try:
            if hasattr(module, 'thread') and module.thread.is_alive():
                module.thread.join(timeout=0.35)
        except Exception:
            pass
    
    _module_instances.clear()
    gc.collect()


def pytest_sessionfinish(session, exitstatus):
    """Clean up all remaining threads after test session completes."""
    # Final cleanup
    gc.collect()

    # Ensure no non-main thread blocks interpreter shutdown.
    for thread in list(threading.enumerate()):
        if thread is not threading.current_thread() and thread.is_alive():
            try:
                thread.join(timeout=0.35)
            except Exception:
                pass
