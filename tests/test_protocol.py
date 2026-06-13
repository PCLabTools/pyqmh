"""Unit tests for pyqmh.Protocol class."""

import pytest
import time
from queue import PriorityQueue
from pyqmh import Protocol, Message, ProtocolError


class TestProtocolCreation:
    """Test Protocol instantiation."""

    @pytest.mark.unit
    def test_protocol_creation_without_main(self):
        """Test creating a protocol without a main address."""
        proto = Protocol()
        assert proto.main_address is None
        assert len(proto.registered_modules) == 0

    @pytest.mark.unit
    def test_protocol_creation_with_main(self):
        """Test creating a protocol with a main address."""
        proto = Protocol(main_address="main")
        assert proto.main_address == "main"
        assert "main" in proto.registered_modules

    @pytest.mark.unit
    def test_protocol_registers_main_module(self):
        """Test that main address is auto-registered."""
        proto = Protocol(main_address="controller")
        assert "controller" in proto.get_module_names()


class TestModuleRegistration:
    """Test module registration and unregistration."""

    @pytest.mark.unit
    def test_register_module(self, protocol):
        """Test registering a new module."""
        protocol.register_module("worker1")
        assert "worker1" in protocol.get_module_names()

    @pytest.mark.unit
    def test_register_multiple_modules(self, protocol):
        """Test registering multiple modules."""
        protocol.register_module("worker1")
        protocol.register_module("worker2")
        protocol.register_module("worker3")
        names = protocol.get_module_names()
        assert "main" in names
        assert "worker1" in names
        assert "worker2" in names
        assert "worker3" in names

    @pytest.mark.unit
    def test_register_duplicate_module_raises_error(self, protocol):
        """Test that registering duplicate module name raises error."""
        protocol.register_module("worker")
        with pytest.raises(ProtocolError) as exc_info:
            protocol.register_module("worker")
        assert "already registered" in str(exc_info.value)

    @pytest.mark.unit
    def test_unregister_module(self, protocol):
        """Test unregistering a module."""
        protocol.register_module("worker")
        assert "worker" in protocol.get_module_names()
        protocol.unregister_module("worker")
        assert "worker" not in protocol.get_module_names()

    @pytest.mark.unit
    def test_unregister_nonexistent_module_raises_error(self, protocol):
        """Test that unregistering nonexistent module raises error."""
        with pytest.raises(ProtocolError) as exc_info:
            protocol.unregister_module("nonexistent")
        assert "No module registered" in str(exc_info.value)

    @pytest.mark.unit
    def test_get_module_names(self, protocol):
        """Test getting list of registered modules."""
        protocol.register_module("worker1")
        protocol.register_module("worker2")
        names = protocol.get_module_names()
        assert isinstance(names, list)
        assert "main" in names
        assert "worker1" in names
        assert "worker2" in names


class TestMessageSending:
    """Test message sending functionality."""

    @pytest.mark.unit
    def test_send_action_basic(self, protocol):
        """Test sending an action message."""
        protocol.register_module("worker")
        protocol.send_action("worker", "start")
        # Message should be queued, retrieve it
        msg = protocol.receive_message("worker", timeout=1.0)
        assert msg.command == "start"
        assert msg.address == "worker"

    @pytest.mark.unit
    def test_send_action_with_payload(self, protocol):
        """Test sending action with payload."""
        protocol.register_module("worker")
        payload = {"task": "process", "data": [1, 2, 3]}
        protocol.send_action("worker", "execute", payload=payload)
        msg = protocol.receive_message("worker", timeout=1.0)
        assert msg.payload == payload

    @pytest.mark.unit
    def test_send_action_to_nonexistent_module(self, protocol):
        """Test sending to nonexistent module raises error."""
        with pytest.raises(ProtocolError) as exc_info:
            protocol.send_action("nonexistent", "cmd")
        assert "No module registered" in str(exc_info.value)

    @pytest.mark.unit
    def test_send_action_with_priority(self, protocol):
        """Test sending actions with different priorities."""
        protocol.register_module("worker")
        protocol.send_action("worker", "low_priority", priority=99)
        protocol.send_action("worker", "high_priority", priority=1)
        # Higher priority (lower number) should be received first
        msg1 = protocol.receive_message("worker", timeout=1.0)
        assert msg1.command == "high_priority"
        msg2 = protocol.receive_message("worker", timeout=1.0)
        assert msg2.command == "low_priority"


class TestMessageReceiving:
    """Test message receiving functionality."""

    @pytest.mark.unit
    def test_receive_message(self, protocol):
        """Test receiving a message."""
        protocol.register_module("worker")
        protocol.send_action("worker", "test_cmd")
        msg = protocol.receive_message("worker", timeout=1.0)
        assert isinstance(msg, Message)
        assert msg.command == "test_cmd"

    @pytest.mark.unit
    def test_receive_message_timeout(self, protocol):
        """Test receive timeout raises TimeoutError."""
        protocol.register_module("worker")
        with pytest.raises(TimeoutError):
            protocol.receive_message("worker", timeout=0.1)

    @pytest.mark.unit
    def test_receive_from_nonexistent_module(self, protocol):
        """Test receiving from nonexistent module raises error."""
        with pytest.raises(ProtocolError) as exc_info:
            protocol.receive_message("nonexistent", timeout=1.0)
        assert "No module registered" in str(exc_info.value)

    @pytest.mark.unit
    def test_receive_message_fifo_order(self, protocol):
        """Test that messages are received in priority order."""
        protocol.register_module("worker")
        protocol.send_action("worker", "msg1", priority=50)
        protocol.send_action("worker", "msg2", priority=10)
        protocol.send_action("worker", "msg3", priority=30)
        
        msg1 = protocol.receive_message("worker", timeout=1.0)
        msg2 = protocol.receive_message("worker", timeout=1.0)
        msg3 = protocol.receive_message("worker", timeout=1.0)
        
        assert msg1.command == "msg2"  # priority 10
        assert msg2.command == "msg3"  # priority 30
        assert msg3.command == "msg1"  # priority 50


class TestRequestResponse:
    """Test request/response pattern."""

    @pytest.mark.unit
    def test_send_request_creates_response_queue(self, protocol):
        """Test that send_request raises TimeoutError when no response."""
        protocol.register_module("worker")
        
        # Send a request to a module that won't respond
        with pytest.raises(TimeoutError):
            protocol.send_request("worker", "ping", timeout=0.1)

    @pytest.mark.unit
    def test_send_request_response_cycle(self, protocol):
        """Test full request/response cycle."""
        protocol.register_module("worker")
        
        # In a real scenario, the worker would handle this in a thread
        # For testing, we'll simulate the pattern
        protocol.send_action("worker", "process")
        msg = protocol.receive_message("worker", timeout=1.0)
        
        # Simulate the worker sending a response
        response_queue = PriorityQueue()
        request_msg = Message(
            address="worker", command="test", source=response_queue
        )
        protocol.send_response(request_msg, "response_data")
        
        # Retrieve the response
        _, response = response_queue.get(timeout=1.0)
        assert response == "response_data"

    @pytest.mark.unit
    def test_send_response_without_source_raises_error(self, protocol):
        """Test sending response to message without source raises error."""
        msg = Message(address="worker", command="cmd", source=None)
        with pytest.raises(ProtocolError) as exc_info:
            protocol.send_response(msg, "response")
        assert "return address" in str(exc_info.value)

    @pytest.mark.unit
    def test_send_request_success_returns_response(self, protocol):
        """Test successful send_request path returns response object."""
        protocol.register_module("worker")

        def responder():
            request = protocol.receive_message("worker", timeout=1.0)
            protocol.send_response(request, {"ok": True})

        import threading
        t = threading.Thread(target=responder)
        t.start()
        result = protocol.send_request("worker", "ping", timeout=1.0)
        t.join(timeout=1.0)

        assert result == {"ok": True}


class TestBroadcastMessage:
    """Test broadcast functionality."""

    @pytest.mark.unit
    def test_broadcast_to_all_modules(self, protocol):
        """Test broadcasting message to all modules."""
        protocol.register_module("worker1")
        protocol.register_module("worker2")
        protocol.register_module("worker3")
        
        protocol.broadcast_message("shutdown")
        
        msg1 = protocol.receive_message("worker1", timeout=1.0)
        msg2 = protocol.receive_message("worker2", timeout=1.0)
        msg3 = protocol.receive_message("worker3", timeout=1.0)
        msg_main = protocol.receive_message("main", timeout=1.0)
        
        assert msg1.command == "shutdown"
        assert msg2.command == "shutdown"
        assert msg3.command == "shutdown"
        assert msg_main.command == "shutdown"

    @pytest.mark.unit
    def test_broadcast_with_payload(self, protocol):
        """Test broadcasting with payload."""
        protocol.register_module("worker1")
        protocol.register_module("worker2")
        
        payload = {"config": "updated"}
        protocol.broadcast_message("config_update", payload=payload)
        
        msg1 = protocol.receive_message("worker1", timeout=1.0)
        msg2 = protocol.receive_message("worker2", timeout=1.0)
        
        assert msg1.payload == payload
        assert msg2.payload == payload


class TestProtocolEquality:
    """Test Protocol equality and hashing."""

    @pytest.mark.unit
    def test_equal_protocols(self):
        """Test that identical protocols are equal."""
        proto1 = Protocol(main_address="main")
        proto2 = Protocol(main_address="main")
        assert proto1 == proto2

    @pytest.mark.unit
    def test_different_main_address_not_equal(self):
        """Test protocols with different main addresses."""
        proto1 = Protocol(main_address="main1")
        proto2 = Protocol(main_address="main2")
        assert proto1 != proto2

    @pytest.mark.unit
    def test_protocol_inequality_with_non_protocol(self):
        """Test protocol comparison with non-Protocol objects."""
        proto = Protocol(main_address="main")
        assert proto != "not a protocol"
        assert proto != 42

    @pytest.mark.unit
    def test_protocol_hash_is_int(self):
        """Test __hash__ returns an integer."""
        proto = Protocol(main_address="main")
        proto.register_module("worker")
        assert isinstance(hash(proto), int)


class TestProtocolStringRepresentation:
    """Test Protocol string representations."""

    @pytest.mark.unit
    def test_protocol_str(self, protocol):
        """Test __str__ method."""
        str_repr = str(protocol)
        assert "Protocol" in str_repr
        assert "main" in str_repr

    @pytest.mark.unit
    def test_protocol_repr(self, protocol):
        """Test __repr__ method."""
        repr_str = repr(protocol)
        assert "Protocol" in repr_str


class TestProtocolHelpers:
    """Test protocol helper methods not covered elsewhere."""

    @pytest.mark.unit
    def test_get_registered_modules(self, protocol):
        """Test get_registered_modules returns registered names."""
        protocol.register_module("worker1")
        names = protocol.get_registered_modules()
        assert "main" in names
        assert "worker1" in names
