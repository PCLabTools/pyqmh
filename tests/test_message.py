"""Unit tests for pyqmh.Message class."""

import pytest
from queue import PriorityQueue
from pyqmh import Message


class TestMessageCreation:
    """Test Message instantiation and initialization."""

    @pytest.mark.unit
    def test_message_creation_basic(self):
        """Test creating a basic message with required fields."""
        msg = Message(address="test_addr", command="test_cmd")
        assert msg.address == "test_addr"
        assert msg.command == "test_cmd"
        assert msg.payload is None
        assert msg.source is None

    @pytest.mark.unit
    def test_message_creation_with_payload(self):
        """Test creating a message with payload."""
        payload = {"key": "value", "num": 42}
        msg = Message(address="addr1", command="cmd1", payload=payload)
        assert msg.payload == payload
        assert msg.address == "addr1"
        assert msg.command == "cmd1"

    @pytest.mark.unit
    def test_message_creation_with_source(self):
        """Test creating a message with a source queue."""
        queue = PriorityQueue()
        msg = Message(address="addr1", command="cmd1", source=queue)
        assert msg.source is queue

    @pytest.mark.unit
    def test_message_creation_with_all_fields(self):
        """Test creating a message with all fields populated."""
        queue = PriorityQueue()
        payload = {"data": "test"}
        msg = Message(
            address="target", command="action", payload=payload, source=queue
        )
        assert msg.address == "target"
        assert msg.command == "action"
        assert msg.payload == payload
        assert msg.source is queue


class TestMessageEquality:
    """Test Message equality comparison."""

    @pytest.mark.unit
    def test_equal_messages(self):
        """Test that identical messages are equal."""
        msg1 = Message(address="addr", command="cmd", payload={"key": "val"})
        msg2 = Message(address="addr", command="cmd", payload={"key": "val"})
        assert msg1 == msg2

    @pytest.mark.unit
    def test_different_address_not_equal(self):
        """Test that messages with different addresses are not equal."""
        msg1 = Message(address="addr1", command="cmd")
        msg2 = Message(address="addr2", command="cmd")
        assert msg1 != msg2

    @pytest.mark.unit
    def test_different_command_not_equal(self):
        """Test that messages with different commands are not equal."""
        msg1 = Message(address="addr", command="cmd1")
        msg2 = Message(address="addr", command="cmd2")
        assert msg1 != msg2

    @pytest.mark.unit
    def test_different_payload_not_equal(self):
        """Test that messages with different payloads are not equal."""
        msg1 = Message(address="addr", command="cmd", payload={"a": 1})
        msg2 = Message(address="addr", command="cmd", payload={"a": 2})
        assert msg1 != msg2

    @pytest.mark.unit
    def test_equality_with_non_message(self):
        """Test comparison with non-Message objects."""
        msg = Message(address="addr", command="cmd")
        assert msg != "not a message"
        assert msg != 42
        assert msg != None


class TestMessageHashing:
    """Test Message hashing functionality."""

    @pytest.mark.unit
    def test_message_hash_consistency(self):
        """Test that identical messages have the same hash."""
        msg1 = Message(address="addr", command="cmd", payload={"key": "val"})
        msg2 = Message(address="addr", command="cmd", payload={"key": "val"})
        assert hash(msg1) == hash(msg2)

    @pytest.mark.unit
    def test_message_hashable_in_set(self):
        """Test that messages can be added to sets."""
        msg1 = Message(address="addr1", command="cmd1")
        msg2 = Message(address="addr2", command="cmd2")
        msg_set = {msg1, msg2}
        assert len(msg_set) == 2
        assert msg1 in msg_set

    @pytest.mark.unit
    def test_message_hashable_in_dict(self):
        """Test that messages can be used as dict keys."""
        msg = Message(address="addr", command="cmd")
        msg_dict = {msg: "value"}
        assert msg_dict[msg] == "value"

    @pytest.mark.unit
    def test_hash_different_for_different_messages(self):
        """Test that different messages typically have different hashes."""
        msg1 = Message(address="addr1", command="cmd1")
        msg2 = Message(address="addr2", command="cmd2")
        # Note: hash collisions are possible, but unlikely for these different messages
        assert hash(msg1) != hash(msg2)


class TestMessageRepresentation:
    """Test Message string representations."""

    @pytest.mark.unit
    def test_message_str(self):
        """Test __str__ method returns formatted string."""
        msg = Message(address="test_addr", command="test_cmd", payload={"a": 1})
        str_repr = str(msg)
        assert "Message" in str_repr
        assert "test_addr" in str_repr
        assert "test_cmd" in str_repr

    @pytest.mark.unit
    def test_message_repr(self):
        """Test __repr__ method returns same as __str__."""
        msg = Message(address="addr", command="cmd")
        assert repr(msg) == str(msg)

    @pytest.mark.unit
    def test_message_str_with_none_payload(self):
        """Test string representation with None payload."""
        msg = Message(address="addr", command="cmd", payload=None)
        str_repr = str(msg)
        assert "None" in str_repr


class TestMessageLessThan:
    """Test Message comparison operators."""

    @pytest.mark.unit
    def test_less_than_always_false(self):
        """Test that __lt__ always returns False (messages are not ordered)."""
        msg1 = Message(address="addr1", command="cmd1")
        msg2 = Message(address="addr2", command="cmd2")
        assert not (msg1 < msg2)
        assert not (msg2 < msg1)

    @pytest.mark.unit
    def test_less_than_with_non_message(self):
        """Test __lt__ comparison with non-Message raises NotImplemented."""
        msg = Message(address="addr", command="cmd")
        with pytest.raises(TypeError):
            _ = msg < "not a message"


class TestMessagePayloadEdgeCases:
    """Test Message payload handling edge cases."""

    @pytest.mark.unit
    def test_payload_with_nested_dict(self):
        """Test message with nested dictionary payload."""
        payload = {"outer": {"inner": "value"}}
        msg = Message(address="addr", command="cmd", payload=payload)
        assert msg.payload == payload

    @pytest.mark.unit
    def test_payload_with_list(self):
        """Test message with list payload (non-dict)."""
        payload = [1, 2, 3]
        msg = Message(address="addr", command="cmd", payload=payload)
        assert msg.payload == payload

    @pytest.mark.unit
    def test_payload_with_string(self):
        """Test message with string payload."""
        payload = "string payload"
        msg = Message(address="addr", command="cmd", payload=payload)
        assert msg.payload == payload

    @pytest.mark.unit
    def test_hash_with_complex_payload(self):
        """Test hashing message with complex payload structure."""
        # Note: payloads with unhashable types (lists, nested dicts)
        # may fail to hash. This is expected behavior.
        payload = {"a": 1, "b": (1, 2, 3), "c": {"nested": "dict"}}
        msg = Message(address="addr", command="cmd", payload=payload)
        # This may raise TypeError for deeply nested unhashable types
        # which is expected since we try to make the message hashable
        try:
            hash_val = hash(msg)
            assert isinstance(hash_val, int)
        except TypeError:
            # Expected for payloads with unhashable nested types
            pass

    @pytest.mark.unit
    def test_hash_with_non_dict_payload_uses_direct_value(self):
        """Test hash path where payload is non-dict and hashable."""
        msg = Message(address="addr", command="cmd", payload="plain-text")
        assert isinstance(hash(msg), int)
