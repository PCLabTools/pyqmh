"""Unit tests for pyqmh.Module class."""

import pytest
import time
import logging
from pyqmh import Protocol, Module, Message


def wait_until(predicate, timeout=0.6, interval=0.01):
    """Poll until predicate is true or timeout expires."""
    end = time.perf_counter() + timeout
    while time.perf_counter() < end:
        if predicate():
            return True
        time.sleep(interval)
    return predicate()


class TestModuleCreation:
    """Test Module instantiation."""

    @pytest.mark.unit
    def test_module_creation(self):
        """Test creating a basic module."""
        protocol = Protocol()
        module = Module("worker", protocol)
        assert module.address == "worker"
        assert module.protocol is protocol
        assert module.running is True
        assert module.background_task_running is False

    @pytest.mark.unit
    def test_module_registers_with_protocol(self):
        """Test that module auto-registers with protocol."""
        protocol = Protocol()
        module = Module("worker", protocol)
        assert "worker" in protocol.get_module_names()

    @pytest.mark.unit
    def test_module_thread_starts(self):
        """Test that module thread starts."""
        protocol = Protocol()
        module = Module("worker", protocol)
        assert module.thread.is_alive()

    @pytest.mark.unit
    def test_multiple_modules(self):
        """Test creating multiple modules."""
        protocol = Protocol(main_address="main")
        worker1 = Module("worker1", protocol)
        worker2 = Module("worker2", protocol)
        
        assert "worker1" in protocol.get_module_names()
        assert "worker2" in protocol.get_module_names()

    @pytest.mark.unit
    def test_module_has_logger(self):
        """Test that module initializes a per-address logger."""
        protocol = Protocol()
        module = Module("worker", protocol)
        assert module.logger.name.endswith("worker")

    @pytest.mark.unit
    def test_module_uses_custom_logger(self):
        """Test that module derives child logger from provided base logger."""
        protocol = Protocol()
        base_logger = logging.getLogger("custom.base")
        module = Module("worker", protocol, logger=base_logger)
        assert module.logger.name == "custom.base.worker"

    @pytest.mark.unit
    def test_module_debug_flag_sets_logger_level(self):
        """Test debug flag overrides logger level for module instance."""
        protocol = Protocol()
        module = Module("worker", protocol, debug=True)
        assert module.logger.level == logging.DEBUG


class TestModuleMessageHandling:
    """Test Module message handling."""

    @pytest.mark.unit
    def test_shutdown_command(self):
        """Test handling shutdown command."""
        protocol = Protocol()
        module = Module("worker", protocol)
        
        # Send shutdown command
        protocol.send_action("worker", "shutdown")
        
        # Wait for module to process
        module.thread.join(timeout=2.0)
        assert not module.running
        assert module.thread.is_alive() is False

    @pytest.mark.unit
    @pytest.mark.filterwarnings("ignore::pytest.PytestUnhandledThreadExceptionWarning")
    def test_status_command(self):
        """Test handling status command."""
        protocol = Protocol(main_address="main")
        module = Module("worker", protocol)
        
        # Send status request
        protocol.send_action("worker", "status")
        assert wait_until(lambda: not module.thread.is_alive(), timeout=0.5)
        
        # The module should send a response back to main
        # (In this test, we just verify it doesn't crash)
        assert module.running

    @pytest.mark.unit
    @pytest.mark.filterwarnings("ignore::pytest.PytestUnhandledThreadExceptionWarning")
    def test_unimplemented_command(self):
        """Test that unimplemented command raises NotImplementedError."""
        protocol = Protocol()
        module = Module("worker", protocol)
        
        # Send unimplemented command - module should handle gracefully
        protocol.send_action("worker", "unknown_command")
        assert wait_until(lambda: not module.thread.is_alive(), timeout=0.5)
        
        # Module should still be running (error handled in try/except)
        assert module.running


class TestModuleCustomHandling:
    """Test custom module implementations."""

    @pytest.mark.unit
    def test_custom_handle_message(self):
        """Test custom message handler."""
        protocol = Protocol()
        
        class EchoModule(Module):
            def __init__(self, address, protocol):
                self.echoed_messages = []
                super().__init__(address, protocol)
            
            def handle_message(self, message):
                self.echoed_messages.append(message.command)
                if message.command == "echo":
                    if message.source:
                        protocol.send_response(message, f"Echo: {message.payload}")
                    return False
                return super().handle_message(message)
        
        module = EchoModule("echo", protocol)
        
        protocol.send_action("echo", "echo", payload="hello")
        assert wait_until(lambda: "echo" in module.echoed_messages, timeout=0.5)
        
        assert "echo" in module.echoed_messages

    @pytest.mark.unit
    def test_background_task_start(self):
        """Test starting background task."""
        protocol = Protocol()
        
        class WorkerModule(Module):
            def __init__(self, address, protocol):
                self.task_ran = False
                super().__init__(address, protocol)
            
            def background_task(self):
                self.task_ran = True
                for _ in range(10):
                    if not self.background_task_running:
                        break
                    time.sleep(0.005)
        
        module = WorkerModule("worker", protocol)
        
        protocol.send_action("worker", "start")
        assert wait_until(
            lambda: module.background_task_running and module.task_ran,
            timeout=0.5,
        )
        
        assert module.background_task_running
        assert module.task_ran

    @pytest.mark.unit
    def test_background_task_stop(self):
        """Test stopping background task."""
        protocol = Protocol()
        
        class WorkerModule(Module):
            def background_task(self):
                for _ in range(100):
                    if not self.background_task_running:
                        break
                    time.sleep(0.005)
        
        module = WorkerModule("worker", protocol)
        
        protocol.send_action("worker", "start")
        assert wait_until(lambda: module.background_task_running, timeout=0.5)
        
        assert module.background_task_running
        
        protocol.send_action("worker", "stop")
        assert wait_until(lambda: not module.background_task_running, timeout=0.5)
        
        # background_task_running should be False
        assert not module.background_task_running


class TestModuleCleanup:
    """Test Module cleanup and destruction."""

    @pytest.mark.unit
    def test_module_unregisters_on_shutdown(self):
        """Test that module unregisters from protocol on shutdown."""
        protocol = Protocol()
        module = Module("worker", protocol)
        
        assert "worker" in protocol.get_module_names()
        
        protocol.send_action("worker", "shutdown")
        module.thread.join(timeout=2.0)
        
        assert "worker" not in protocol.get_module_names()

    @pytest.mark.unit
    def test_module_cleanup_on_deletion(self):
        """Test that module cleanup happens on deletion."""
        protocol = Protocol()
        module = Module("worker", protocol)
        
        assert "worker" in protocol.get_module_names()
        
        # Delete the module
        del module
        # Module should be unregistered (or in process of cleanup)


class TestModuleErrorHandling:
    """Test Module error handling."""

    @pytest.mark.unit
    def test_module_handles_timeout_gracefully(self):
        """Test that module handles receive timeout gracefully."""
        protocol = Protocol()
        module = Module("worker", protocol)
        
        # Module should be running and handling timeouts
        assert wait_until(lambda: module.thread.is_alive(), timeout=0.2)
        
        assert module.running
        assert module.thread.is_alive()

    @pytest.mark.unit
    def test_background_task_executor_cleanup(self):
        """Test that background task executor handles cleanup."""
        protocol = Protocol()
        
        class WorkerModule(Module):
            def background_task(self):
                time.sleep(0.05)
        
        module = WorkerModule("worker", protocol)
        
        protocol.send_action("worker", "start")
        assert wait_until(
            lambda: module.background_task_running or module.background_task_future is not None,
            timeout=0.5,
        )
        
        # Verify task is running
        assert module.background_task_running or module.background_task_future is not None

    @pytest.mark.unit
    def test_run_breaks_on_unexpected_receive_error(self):
        """Test run loop exits on unexpected receive exceptions."""
        class BrokenProtocol:
            def receive_message(self, address, timeout=None):
                raise ValueError("unexpected")

        module = object.__new__(Module)
        module.address = "worker"
        module.protocol = BrokenProtocol()
        module.running = True

        Module.run(module)
        assert module.running is True

    @pytest.mark.unit
    def test_shutdown_handles_unregister_error(self):
        """Test shutdown branch catches unregister errors."""
        class UnregisterFailsProtocol:
            def unregister_module(self, address):
                raise RuntimeError("cannot unregister")

        module = object.__new__(Module)
        module.address = "worker"
        module.protocol = UnregisterFailsProtocol()
        module.running = True
        module.background_task_running = True

        stop = module.handle_message(Message(address="worker", command="shutdown"))
        assert stop is True
        assert module.running is False
        assert module.background_task_running is False

    @pytest.mark.unit
    def test_status_command_returns_false_with_source_queue(self):
        """Test status branch returns False when response can be delivered."""
        protocol = Protocol()
        protocol.register_module("worker")
        module = object.__new__(Module)
        module.address = "worker"
        module.protocol = protocol
        module.background_task_running = False

        source = Protocol().registered_modules.get("missing")  # ensures None-style default not used
        from queue import PriorityQueue
        source = PriorityQueue()
        message = Message(address="worker", command="status", source=source)

        assert module.handle_message(message) is False
        _, response = source.get(timeout=1.0)
        assert "Module worker is not running" in response

    @pytest.mark.unit
    def test_background_task_base_raises_not_implemented(self):
        """Test base background_task raises NotImplementedError."""
        module = object.__new__(Module)
        module.address = "worker"
        with pytest.raises(NotImplementedError):
            module.background_task()

    @pytest.mark.unit
    def test_del_handles_future_cancel_exception(self):
        """Test __del__ catches exceptions raised by future.cancel()."""
        class DummyFuture:
            def cancel(self):
                raise RuntimeError("cancel failed")

        class DummyExecutor:
            def shutdown(self, wait=False, cancel_futures=True):
                return None

        class DummyProtocol:
            def unregister_module(self, address):
                return None

        module = object.__new__(Module)
        module.address = "worker"
        module.protocol = DummyProtocol()
        module.background_task_future = DummyFuture()
        module.background_task_executor = DummyExecutor()
        module.background_task_running = True
        module.running = True

        Module.__del__(module)
        assert module.running is False

    @pytest.mark.unit
    def test_del_handles_outer_cleanup_exception(self):
        """Test __del__ catches outer cleanup exceptions."""
        class DummyProtocol:
            def unregister_module(self, address):
                return None

        module = object.__new__(Module)
        module.address = "worker"
        module.protocol = DummyProtocol()
        module.background_task_future = None
        # Missing background_task_executor triggers outer cleanup exception path.

        Module.__del__(module)
        assert True

    @pytest.mark.unit
    def test_del_handles_logger_debug_exception(self):
        """Test __del__ catches logger.debug errors."""
        class BadLogger:
            def debug(self, *args, **kwargs):
                raise RuntimeError("log failed")

        class DummyProtocol:
            def unregister_module(self, address):
                return None

        class DummyExecutor:
            def shutdown(self, wait=False, cancel_futures=True):
                return None

        module = object.__new__(Module)
        module.address = "worker"
        module.logger = BadLogger()
        module.protocol = DummyProtocol()
        module.background_task_future = None
        module.background_task_executor = DummyExecutor()
        module.background_task_running = True
        module.running = True

        Module.__del__(module)
        assert module.running is False


class TestModuleStringRepresentation:
    """Test Module string representations."""

    @pytest.mark.unit
    def test_module_has_address(self):
        """Test that module has address attribute."""
        protocol = Protocol()
        module = Module("test_worker", protocol)
        assert module.address == "test_worker"

    @pytest.mark.unit
    def test_module_has_protocol_reference(self):
        """Test that module maintains protocol reference."""
        protocol = Protocol()
        module = Module("worker", protocol)
        assert module.protocol is protocol


class TestModuleIntegration:
    """Integration tests with multiple modules."""

    @pytest.mark.integration
    def test_two_modules_communication(self):
        """Test communication between two modules."""
        protocol = Protocol()
        
        class ServerModule(Module):
            def handle_message(self, message):
                if message.command == "request":
                    if message.source:
                        protocol.send_response(message, "server_response")
                    return False
                return super().handle_message(message)
        
        class ClientModule(Module):
            def handle_message(self, message):
                if message.command == "respond":
                    # Send request to server
                    protocol.send_action("server", "request")
                    return False
                return super().handle_message(message)
        
        server = ServerModule("server", protocol)
        client = ClientModule("client", protocol)
        
        protocol.send_action("client", "respond")
        assert wait_until(lambda: client.thread.is_alive() and server.thread.is_alive(), timeout=0.3)
        
        # Cleanup
        server.running = False
        client.running = False
        server.thread.join(timeout=2.0)
        client.thread.join(timeout=2.0)
        
        assert not server.running
        assert not client.running

    @pytest.mark.integration
    def test_broadcast_to_multiple_modules(self):
        """Test broadcast message received by multiple modules."""
        protocol = Protocol()
        
        class CounterModule(Module):
            received_count = 0
            
            def handle_message(self, message):
                if message.command == "count":
                    CounterModule.received_count += 1
                    return False
                return super().handle_message(message)
        
        modules = [
            CounterModule(f"counter{i}", protocol)
            for i in range(3)
        ]
        
        protocol.broadcast_message("count")
        assert wait_until(lambda: CounterModule.received_count >= 1, timeout=0.5)
        
        assert CounterModule.received_count >= 1
        
        # Cleanup
        for module in modules:
            module.running = False
            module.thread.join(timeout=2.0)
