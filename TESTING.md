# pyqmh Test Suite Summary

## Overview

Comprehensive unit and integration test suite with **81 tests** and **100% code coverage**.

Latest validated full run:

- `81 passed in ~6s`
- `100%` coverage for all package modules
- Clean test-process exit with robust thread cleanup (no keyboard interrupt required)

## Test Files

### test_message.py (22 tests)

Tests for the `Message` class:

**TestMessageCreation** (4 tests)

- Basic message creation with required fields
- Message creation with payload
- Message creation with source queue
- Message with all fields populated

**TestMessageEquality** (5 tests)

- Equality comparison for identical messages
- Inequality for different address/command/payload
- Comparison with non-Message objects

**TestMessageHashing** (4 tests)

- Hash consistency for identical messages
- Messages usable in sets and as dict keys
- Different messages have different hashes

**TestMessageRepresentation** (3 tests)

- String representation (`__str__`)
- Repr output (`__repr__`)
- String representation with `None` payload

**TestMessageLessThan** (2 tests)

- Less-than comparison behavior
- Comparison with non-Message objects

**TestMessagePayloadEdgeCases** (5 tests)

- Nested dictionary payloads
- List payloads
- String payloads
- Hashing with complex payload structures
- Hash path for non-dict payloads

### test_protocol.py (33 tests)

Tests for the `Protocol` class:

**TestProtocolCreation** (3 tests)

- Protocol without main address
- Protocol with main address
- Auto-registration of main module

**TestModuleRegistration** (6 tests)

- Register single module
- Register multiple modules
- Error on duplicate registration
- Unregister modules
- Error on unregistering nonexistent module
- Get list of module names

**TestMessageSending** (4 tests)

- Send basic action messages
- Send action with payload
- Error on sending to nonexistent module
- Send with different priorities

**TestMessageReceiving** (4 tests)

- Receive messages
- Timeout handling
- Error on receiving from nonexistent module
- Message ordering by priority

**TestRequestResponse** (4 tests)

- Request timeout handling
- Full request/response cycle
- Error when sending response without source
- Successful `send_request` return path

**TestBroadcastMessage** (2 tests)

- Broadcast to all registered modules
- Broadcast with payload

**TestProtocolEquality** (4 tests)

- Protocol equality comparison
- Inequality for different main addresses
- Inequality with non-Protocol objects
- Protocol hash behavior

**TestProtocolStringRepresentation** (2 tests)

- `__str__` method
- `__repr__` method

**TestProtocolHelpers** (1 test)

- `get_registered_modules` helper behavior

### test_module.py (26 tests)

Tests for the `Module` class:

**TestModuleCreation** (7 tests)

- Basic module creation
- Auto-registration with protocol
- Thread startup
- Multiple module creation
- Module logger creation
- Custom logger hierarchy usage
- Debug flag logger-level behavior

**TestModuleMessageHandling** (3 tests)

- Shutdown command handling
- Status command handling
- Unimplemented command handling

**TestModuleCustomHandling** (3 tests)

- Custom message handlers
- Background task start
- Background task stop

**TestModuleCleanup** (2 tests)

- Module unregisters on shutdown
- Cleanup on deletion

**TestModuleErrorHandling** (9 tests)

- Graceful timeout handling
- Executor cleanup
- Run loop break on unexpected receive error
- Shutdown path when unregister fails
- Status response path with source queue
- Base `background_task` not implemented path
- `__del__` path when `future.cancel()` fails
- `__del__` outer cleanup exception path
- `__del__` logger debug exception path

**TestModuleStringRepresentation** (2 tests)

- Address attribute
- Protocol reference

**TestModuleIntegration** (2 tests)

- Two-module communication (integration)
- Broadcast to multiple modules (integration)

## Running Tests

### Install Test Dependencies

```bash
pip install -e ".[test]"
```

### Run All Tests

```bash
pytest tests/
```

### Run with Verbose Output

```bash
pytest tests/ -v
```

### Run with Coverage Report

```bash
pytest tests/ --cov=src/pyqmh --cov-report=term-missing -q --tb=no
```

### Run Only Unit Tests

```bash
pytest tests/ -m unit
```

### Run Only Integration Tests

```bash
pytest tests/ -m integration
```

### Run Specific Test Class

```bash
pytest tests/test_protocol.py::TestMessageSending -v
```

### Run Specific Test

```bash
pytest tests/test_message.py::TestMessageCreation::test_message_creation_basic -v
```

## Code Coverage

| Module | Statements | Coverage |
| -------- | -----------: | ---------: |
| `__init__.py` | 4 | 100% |
| `message.py` | 27 | 100% |
| `module.py` | 87 | 100% |
| `protocol.py` | 69 | 100% |
| **Total** | **187** | **100%** |

## Test Markers

Tests are marked with pytest markers for easy filtering:

- `@pytest.mark.unit` - Unit tests
- `@pytest.mark.integration` - Integration tests

## Fixtures and Cleanup

`tests/conftest.py` provides shared fixtures:

- `protocol` - Fresh `Protocol` instance for testing
- `message` - Basic `Message` instance
- `response_queue` - `PriorityQueue` for response testing

Cleanup behavior:

- Autouse fixture tracks created modules and shuts them down after each test
- Threads are joined during teardown/session finish to avoid interpreter shutdown hangs
- Manual per-test cleanup blocks were reduced to keep tests concise and fast

## Key Testing Patterns

### Thread Safety and Exit Reliability

Module tests verify thread-safe behavior in the message loop and background tasks while ensuring tests exit cleanly.

### Error and Edge-Case Coverage

Tests verify exception paths and edge cases, including:

- Duplicate/unregistered module operations
- Missing response return addresses
- Unexpected receive-loop exceptions
- Destructor cleanup exception paths

### Message Priority Validation

Tests verify priority ordering semantics (lower number means higher priority).

### Runtime Optimization

Tests use short polling (`wait_until`) instead of long fixed sleeps to reduce suite runtime while preserving determinism.

## Maintenance Checklist

- Run full suite: `pytest tests/ -v`
- Verify collection count: `pytest tests/ --collect-only -q`
- Verify coverage: `pytest tests/ --cov=src/pyqmh --cov-report=term-missing -q --tb=no`
- If counts or coverage changed, update [README.md](README.md) and [TESTING.md](TESTING.md)
- Keep thread cleanup robust in [tests/conftest.py](tests/conftest.py) (no hangs, clean interpreter exit)
- Prefer `wait_until` over long fixed sleeps in [tests/test_module.py](tests/test_module.py)
