"""
file: module.py
description: Defines the Module class for representing individual modules in the Queued Message Handling (QMH) Framework, including methods for handling messages and performing background tasks.
author: PCLabTools (https://github.com/PCLabTools)
"""

from .protocol import Protocol
from .message import Message
from threading import Thread
from concurrent.futures import ThreadPoolExecutor
import logging
from typing import Optional

class Module:

    def _get_logger(self) -> logging.Logger:
        """Return the module logger, even for partially initialized instances."""
        return getattr(self, "logger", logging.getLogger("pyqmh.module"))
    
    def __init__(self, address: str, protocol: Protocol, logger: Optional[logging.Logger] = None, debug: Optional[bool] = None):
        """Initializes a module with the specified address and protocol, registers itself with the protocol, and starts its message handling thread
        
        Args:
            address (str): The unique address for the module to register with the protocol
            protocol (Protocol): The protocol instance to register with and use for communication
            logger (logging.Logger, optional): Optional base logger. Defaults to None.
            debug (bool, optional): If provided, overrides logger level for this module.
        """
        self.address = address
        self.protocol = protocol
        base_logger = logger if logger is not None else logging.getLogger("pyqmh.module")
        self.logger = base_logger.getChild(self.address)
        if debug is not None:
            self.logger.setLevel(logging.DEBUG if debug else logging.INFO)
        self.protocol.register_module(self.address)
        self.background_task_executor = ThreadPoolExecutor(max_workers=1)
        self.background_task_future = None
        self.background_task_running = False
        self.running = True
        self.thread = Thread(target=self.run)
        self.logger.debug("Module initialized and registered with protocol")
        self.thread.start()

    def __del__(self):
        """Unregisters the module from the protocol when it is destroyed
        """
        logger = self._get_logger()
        try:
            logger.debug("Unregistering module from protocol")
        except:
            pass
        try:
            self.protocol.unregister_module(self.address)
        except:
            pass
        try:
            self.running = False
            # Stop background task if running
            self.background_task_running = False
            if self.background_task_future is not None:
                try:
                    self.background_task_future.cancel()
                except:
                    pass
            # Shutdown executor without waiting and cancel queued tasks
            self.background_task_executor.shutdown(wait=False, cancel_futures=True)
        except:
            pass

    def run(self):
        """Main loop for the module to continuously process incoming messages
        """
        logger = self._get_logger()
        logger.debug("Starting main loop")
        while self.running:
            try:
                message = self.protocol.receive_message(self.address, timeout=0.2)
            except TimeoutError:
                continue
            except:
                logger.debug("Stopping main loop after receive_message exception", exc_info=True)
                break
            if self.handle_message(message):
                break

    def handle_message(self, message: Message) -> bool:
        """Handles an incoming message and returns True if the module should stop running, otherwise False

        Args:
            message (Message): The incoming message to handle

        Returns:
            bool: True if the module should stop running, False otherwise
        """
        logger = self._get_logger()
        if message.command == "shutdown":
            logger.debug("Received shutdown command")
            self.running = False
            self.background_task_running = False
            try:
                self.protocol.unregister_module(self.address)
            except:
                pass
            return True
        if message.command == "start":
            logger.debug("Received start command")
            if not self.background_task_running:
                self.background_task_running = True
                self.background_task_future = self.background_task_executor.submit(self.background_task)
            return False
        if message.command == "stop":
            logger.debug("Received stop command")
            if self.background_task_running:
                self.background_task_running = False
                # Don't block on result(); let the task exit naturally when it checks the flag
            return False
        if message.command == "status":
            logger.debug("Received status command")
            self.protocol.send_response(message, f"Module {self.address} is {('running' if self.background_task_running else 'not running')}")
            return False
        raise NotImplementedError(f"Subclasses must implement handle_message method for {message.command} command")

    def background_task(self):
        """Background task that the module can perform while running (optional)
        """
        raise NotImplementedError(f"Subclasses can implement background_task method if needed for {self.address} module")