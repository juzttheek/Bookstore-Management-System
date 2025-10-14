"""
Message Bus Module
This module implements the messaging system for inter-agent communication.

The message bus enables agents to communicate asynchronously through a publish-subscribe
pattern. Agents can publish messages to the bus and subscribe to receive messages based
on various filters (message type, sender, receiver, or custom predicates).

Features:
- Priority-based message handling
- Topic-based and direct messaging
- Message filtering by type, sender, receiver, or custom predicates
- Message history and statistics
- Thread-safe operations (optional)
"""

from collections import defaultdict, deque
from typing import Any, Callable, List, Optional, Dict, Set
from enum import Enum
from datetime import datetime
import logging


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MessageType(Enum):
    """
    Standard message types for bookstore agent communication.
    """
    # Inventory-related messages
    PURCHASE_COMPLETED = "purchase_completed"
    RESTOCK_REQUEST = "restock_request"
    RESTOCK_COMPLETED = "restock_completed"
    LOW_STOCK_ALERT = "low_stock_alert"
    OUT_OF_STOCK_ALERT = "out_of_stock_alert"
    
    # Order-related messages
    ORDER_CREATED = "order_created"
    ORDER_UPDATED = "order_updated"
    ORDER_COMPLETED = "order_completed"
    ORDER_CANCELLED = "order_cancelled"
    
    # Customer-related messages
    CUSTOMER_REGISTERED = "customer_registered"
    VIP_STATUS_CHANGED = "vip_status_changed"
    LOYALTY_POINTS_UPDATED = "loyalty_points_updated"
    
    # Employee-related messages
    EMPLOYEE_ASSIGNED = "employee_assigned"
    TASK_COMPLETED = "task_completed"
    
    # General messages
    NOTIFICATION = "notification"
    QUERY = "query"
    RESPONSE = "response"
    BROADCAST = "broadcast"
    
    @classmethod
    def from_string(cls, type_str: str):
        """Convert string to MessageType enum."""
        try:
            return cls(type_str)
        except ValueError:
            return None


class MessagePriority(Enum):
    """
    Message priority levels for processing order.
    """
    LOW = 0
    NORMAL = 1
    HIGH = 2
    URGENT = 3


class Message:
    """
    Represents a message that can be sent between agents.
    
    Attributes:
        sender_id: ID of the sending agent
        receiver_id: ID of the receiving agent (None for broadcast)
        message_type: Type/category of the message (MessageType or str)
        content: Message content (can be any type)
        priority: Message priority level
        timestamp: When the message was created
        metadata: Additional metadata dictionary
    """
    
    def __init__(
        self,
        sender_id: Any,
        receiver_id: Optional[Any],
        message_type: Any,
        content: Any,
        priority: MessagePriority = MessagePriority.NORMAL,
        metadata: Optional[Dict] = None
    ):
        """
        Initialize a message.
        
        Args:
            sender_id: ID of the sending agent
            receiver_id: ID of the receiving agent (None for broadcast)
            message_type: Type/category of the message (MessageType or str)
            content: Message content (can be any type)
            priority: Message priority level (default: NORMAL)
            metadata: Additional metadata dictionary
        """
        self.sender_id = sender_id
        self.receiver_id = receiver_id
        
        # Handle MessageType enum or string
        if isinstance(message_type, MessageType):
            self.message_type = message_type.value
        else:
            self.message_type = message_type
            
        self.content = content
        self.priority = priority
        self.timestamp = datetime.now()
        self.metadata = metadata or {}
        self._id = id(self)  # Unique message ID
        
    def __repr__(self):
        """String representation of the message."""
        return (f"Message(id={self._id}, type={self.message_type}, "
                f"from={self.sender_id}, to={self.receiver_id}, "
                f"priority={self.priority.name})")
    
    def to_dict(self):
        """Convert message to dictionary for serialization."""
        return {
            'id': self._id,
            'sender_id': self.sender_id,
            'receiver_id': self.receiver_id,
            'message_type': self.message_type,
            'content': self.content,
            'priority': self.priority.name,
            'timestamp': self.timestamp.isoformat(),
            'metadata': self.metadata
        }


class Subscription:
    """
    Represents a subscription to messages on the message bus.
    
    Attributes:
        subscriber_id: ID of the subscribing agent
        callback: Function to call when matching message arrives
        message_types: Set of message types to subscribe to (None for all)
        sender_filter: Filter by sender ID (None for all)
        receiver_filter: Filter by receiver ID (None for all)
        custom_filter: Custom filter function
    """
    
    def __init__(
        self,
        subscriber_id: Any,
        callback: Callable[[Message], None],
        message_types: Optional[Set[str]] = None,
        sender_filter: Optional[Any] = None,
        receiver_filter: Optional[Any] = None,
        custom_filter: Optional[Callable[[Message], bool]] = None
    ):
        """
        Initialize a subscription.
        
        Args:
            subscriber_id: ID of the subscribing agent
            callback: Function to call when matching message arrives
            message_types: Set of message types to subscribe to (None for all)
            sender_filter: Filter by sender ID (None for all)
            receiver_filter: Filter by receiver ID (None for all)
            custom_filter: Custom filter function taking Message and returning bool
        """
        self.subscriber_id = subscriber_id
        self.callback = callback
        self.message_types = message_types
        self.sender_filter = sender_filter
        self.receiver_filter = receiver_filter
        self.custom_filter = custom_filter
        self._id = id(self)  # Unique subscription ID
        
    def matches(self, message: Message) -> bool:
        """
        Check if a message matches this subscription's filters.
        
        Args:
            message: Message to check
            
        Returns:
            True if message matches all filters, False otherwise
        """
        # Check message type filter
        if self.message_types and message.message_type not in self.message_types:
            return False
            
        # Check sender filter
        if self.sender_filter is not None and message.sender_id != self.sender_filter:
            return False
            
        # Check receiver filter (None means broadcast, should match)
        if self.receiver_filter is not None:
            if message.receiver_id is not None and message.receiver_id != self.receiver_filter:
                return False
                
        # Check custom filter
        if self.custom_filter and not self.custom_filter(message):
            return False
            
        return True
    
    def __repr__(self):
        """String representation of the subscription."""
        return (f"Subscription(id={self._id}, subscriber={self.subscriber_id}, "
                f"types={self.message_types})")


class MessageBus:
    """
    Message bus for routing messages between agents using publish-subscribe pattern.
    
    The message bus acts as a central hub for agent communication, providing:
    - Message publishing with priority handling
    - Topic-based and direct messaging
    - Flexible subscription filters
    - Message history and statistics
    - Synchronous message processing within simulation steps
    
    Attributes:
        message_queue: Priority queue of pending messages
        subscriptions: List of active subscriptions
        message_history: History of processed messages
        statistics: Message processing statistics
    """
    
    def __init__(self, max_history: int = 1000):
        """
        Initialize the message bus.
        
        Args:
            max_history: Maximum number of messages to keep in history
        """
        self.message_queue = deque()  # Queue of pending messages
        self.subscriptions: List[Subscription] = []  # Active subscriptions
        self.message_history = deque(maxlen=max_history)  # Processed messages
        self.statistics = {
            'published': 0,
            'delivered': 0,
            'processed': 0,
            'by_type': defaultdict(int)
        }
        logger.info("MessageBus initialized")
        
    def publish(self, message: Message) -> None:
        """
        Publish a message to the bus.
        
        The message is added to the queue and will be delivered to matching
        subscribers when process_messages() is called.
        
        Args:
            message: The message to publish
        """
        self.message_queue.append(message)
        self.statistics['published'] += 1
        self.statistics['by_type'][message.message_type] += 1
        
        logger.debug(f"Published: {message}")
        
    def subscribe(
        self,
        subscriber_id: Any,
        callback: Callable[[Message], None],
        message_types: Optional[List[str]] = None,
        sender_filter: Optional[Any] = None,
        receiver_filter: Optional[Any] = None,
        custom_filter: Optional[Callable[[Message], bool]] = None
    ) -> Subscription:
        """
        Subscribe to messages on the bus.
        
        Args:
            subscriber_id: ID of the subscribing agent
            callback: Function to call when matching message arrives
            message_types: List of message types to subscribe to (None for all)
            sender_filter: Filter by sender ID (None for all)
            receiver_filter: Filter by receiver ID (None for all)
            custom_filter: Custom filter function taking Message and returning bool
            
        Returns:
            The created Subscription object
        """
        # Convert message types list to set for efficient lookup
        types_set = set(message_types) if message_types else None
        
        subscription = Subscription(
            subscriber_id=subscriber_id,
            callback=callback,
            message_types=types_set,
            sender_filter=sender_filter,
            receiver_filter=receiver_filter,
            custom_filter=custom_filter
        )
        
        self.subscriptions.append(subscription)
        logger.info(f"Added subscription: {subscription}")
        
        return subscription
        
    def unsubscribe(self, subscription: Subscription) -> bool:
        """
        Remove a subscription from the bus.
        
        Args:
            subscription: The subscription to remove
            
        Returns:
            True if subscription was removed, False if not found
        """
        try:
            self.subscriptions.remove(subscription)
            logger.info(f"Removed subscription: {subscription}")
            return True
        except ValueError:
            logger.warning(f"Subscription not found: {subscription}")
            return False
            
    def unsubscribe_all(self, subscriber_id: Any) -> int:
        """
        Remove all subscriptions for a specific subscriber.
        
        Args:
            subscriber_id: ID of the subscriber
            
        Returns:
            Number of subscriptions removed
        """
        original_count = len(self.subscriptions)
        self.subscriptions = [
            sub for sub in self.subscriptions 
            if sub.subscriber_id != subscriber_id
        ]
        removed = original_count - len(self.subscriptions)
        
        if removed > 0:
            logger.info(f"Removed {removed} subscriptions for {subscriber_id}")
            
        return removed
        
    def process_messages(self) -> int:
        """
        Process all pending messages in the queue.
        
        Messages are processed in priority order (URGENT > HIGH > NORMAL > LOW).
        For each message, all matching subscriptions receive the message via their
        callback function.
        
        This method should be called once per simulation step to ensure
        synchronous message delivery.
        
        Returns:
            Number of messages processed
        """
        if not self.message_queue:
            return 0
            
        # Sort messages by priority (highest first)
        messages = sorted(
            self.message_queue,
            key=lambda m: m.priority.value,
            reverse=True
        )
        self.message_queue.clear()
        
        processed_count = 0
        
        for message in messages:
            # Find matching subscriptions
            matching_subs = [
                sub for sub in self.subscriptions
                if sub.matches(message)
            ]
            
            # Deliver message to each matching subscriber
            for subscription in matching_subs:
                try:
                    subscription.callback(message)
                    self.statistics['delivered'] += 1
                except Exception as e:
                    logger.error(
                        f"Error delivering message {message} to "
                        f"subscriber {subscription.subscriber_id}: {e}"
                    )
            
            # Add to history
            self.message_history.append(message)
            processed_count += 1
            
        self.statistics['processed'] += processed_count
        logger.debug(f"Processed {processed_count} messages")
        
        return processed_count
        
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get message bus statistics.
        
        Returns:
            Dictionary containing statistics about messages
        """
        return {
            'published': self.statistics['published'],
            'delivered': self.statistics['delivered'],
            'processed': self.statistics['processed'],
            'by_type': dict(self.statistics['by_type']),
            'pending': len(self.message_queue),
            'subscriptions': len(self.subscriptions),
            'history_size': len(self.message_history)
        }
        
    def get_messages_by_type(self, message_type: str) -> List[Message]:
        """
        Get all messages of a specific type from history.
        
        Args:
            message_type: Type of messages to retrieve
            
        Returns:
            List of messages matching the type
        """
        return [
            msg for msg in self.message_history
            if msg.message_type == message_type
        ]
        
    def get_messages_for_agent(self, agent_id: Any) -> List[Message]:
        """
        Get all messages sent to or from a specific agent from history.
        
        Args:
            agent_id: ID of the agent
            
        Returns:
            List of messages involving the agent
        """
        return [
            msg for msg in self.message_history
            if msg.sender_id == agent_id or msg.receiver_id == agent_id
        ]
        
    def clear(self) -> None:
        """
        Clear all messages and reset the bus (keeps subscriptions).
        """
        self.message_queue.clear()
        self.message_history.clear()
        logger.info("Message bus cleared")
        
    def reset(self) -> None:
        """
        Reset the message bus completely (removes subscriptions too).
        """
        self.message_queue.clear()
        self.message_history.clear()
        self.subscriptions.clear()
        self.statistics = {
            'published': 0,
            'delivered': 0,
            'processed': 0,
            'by_type': defaultdict(int)
        }
        logger.info("Message bus reset")


# Convenience functions

def create_message(
    sender_id: Any,
    receiver_id: Optional[Any],
    message_type: Any,
    content: Any,
    priority: MessagePriority = MessagePriority.NORMAL,
    **kwargs
) -> Message:
    """
    Create a message with optional metadata.
    
    Args:
        sender_id: ID of the sending agent
        receiver_id: ID of the receiving agent (None for broadcast)
        message_type: Type/category of the message
        content: Message content
        priority: Message priority level
        **kwargs: Additional metadata
        
    Returns:
        Created Message object
    """
    return Message(
        sender_id=sender_id,
        receiver_id=receiver_id,
        message_type=message_type,
        content=content,
        priority=priority,
        metadata=kwargs
    )


def create_broadcast_message(
    sender_id: Any,
    message_type: Any,
    content: Any,
    priority: MessagePriority = MessagePriority.NORMAL
) -> Message:
    """
    Create a broadcast message (no specific receiver).
    
    Args:
        sender_id: ID of the sending agent
        message_type: Type/category of the message
        content: Message content
        priority: Message priority level
        
    Returns:
        Created Message object with receiver_id=None
    """
    return Message(
        sender_id=sender_id,
        receiver_id=None,
        message_type=message_type,
        content=content,
        priority=priority
    )


if __name__ == "__main__":
    # Simple demonstration
    print("Message Bus Module - Phase 5 Implementation")
    print("=" * 60)
    
    # Create message bus
    bus = MessageBus()
    
    # Create sample messages
    msg1 = create_message(
        sender_id="agent_1",
        receiver_id="agent_2",
        message_type=MessageType.PURCHASE_COMPLETED,
        content={"book_id": "123", "quantity": 2}
    )
    
    msg2 = create_broadcast_message(
        sender_id="manager",
        message_type=MessageType.LOW_STOCK_ALERT,
        content={"book_id": "456"},
        priority=MessagePriority.HIGH
    )
    
    # Define callback
    def print_message(msg: Message):
        print(f"Received: {msg.message_type} from {msg.sender_id}")
    
    # Subscribe and publish
    bus.subscribe("agent_2", print_message, message_types=[MessageType.PURCHASE_COMPLETED.value])
    bus.subscribe("employee", print_message, message_types=[MessageType.LOW_STOCK_ALERT.value])
    
    bus.publish(msg1)
    bus.publish(msg2)
    
    # Process messages
    processed = bus.process_messages()
    print(f"\nProcessed {processed} messages")
    print(f"Statistics: {bus.get_statistics()}")
