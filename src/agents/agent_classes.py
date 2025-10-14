"""
Agent Classes Module
This module defines the agent classes for the bookstore multi-agent system.

Agents interact with the ontology to simulate bookstore operations including:
- Customer browsing and purchasing
- Employee inventory management
- Manager oversight and restocking

Agents can communicate via the message bus using publish-subscribe pattern.
"""

from mesa import Agent
import random
import logging
from typing import Optional, List, Dict, Any, Callable
from datetime import datetime

logger = logging.getLogger(__name__)


class BaseBookstoreAgent(Agent):
    """
    Base agent class for all bookstore agents.
    Provides common functionality for ontology access, logging, and messaging.
    
    Agents can publish messages to the message bus and subscribe to receive
    messages from other agents.
    """
    
    def __init__(self, model, name: str = None):
        """
        Initialize the base bookstore agent.
        
        Args:
            model: The model instance the agent belongs to
            name (str): Human-readable name for the agent
        """
        super().__init__(model)
        self.name = name or f"Agent_{self.unique_id}"
        self.actions_log = []
        self.active = True
        self._subscriptions = []  # Track subscriptions for cleanup
        
    def log_action(self, action: str, details: Dict[str, Any] = None):
        """
        Log an action performed by the agent.
        
        Args:
            action (str): Description of the action
            details (dict): Additional details about the action
        """
        log_entry = {
            'step': self.model.schedule.steps if hasattr(self.model.schedule, 'steps') else 0,
            'agent': self.name,
            'action': action,
            'details': details or {},
            'timestamp': datetime.now().isoformat()
        }
        self.actions_log.append(log_entry)
        
        if self.model.verbose:
            print(f"[Step {log_entry['step']}] {self.name}: {action}")
    
    def get_ontology(self):
        """
        Get the ontology instance from the model.
        
        Returns:
            Ontology instance or None
        """
        return getattr(self.model, 'ontology', None)
    
    def get_message_bus(self):
        """
        Get the message bus instance from the model.
        
        Returns:
            MessageBus instance or None
        """
        return getattr(self.model, 'message_bus', None)
    
    def publish_message(
        self,
        receiver_id: Optional[Any] = None,
        message_type: Any = None,
        content: Any = None,
        priority=None,
        topic: str = None
    ):
        """
        Publish a message to the message bus.
        
        Args:
            receiver_id: ID of the receiving agent (None for broadcast)
            message_type: Type/category of the message (optional if using topic)
            content: Message content
            priority: Message priority (uses MessagePriority enum if available)
            topic: Optional topic string for message bus routing
        """
        bus = self.get_message_bus()
        if bus:
            from ..message_bus import Message, MessagePriority
            # Use default priority if not specified
            if priority is None:
                priority = MessagePriority.NORMAL
                
            message = Message(
                sender_id=self.unique_id,
                receiver_id=receiver_id,
                message_type=message_type,
                content=content,
                priority=priority
            )
            bus.publish(message)
            
            self.log_action(
                "Published message",
                {
                    'type': message_type,
                    'receiver': receiver_id,
                    'content': content
                }
            )
    
    def broadcast_message(self, message_type: Any, content: Any, priority=None):
        """
        Broadcast a message to all agents.
        
        Args:
            message_type: Type/category of the message
            content: Message content
            priority: Message priority
        """
        self.publish_message(None, message_type, content, priority)
    
    def subscribe_to_messages(
        self,
        callback: Callable,
        message_types: Optional[List[str]] = None,
        sender_filter: Optional[Any] = None
    ):
        """
        Subscribe to messages on the message bus.
        
        Args:
            callback: Function to call when matching message arrives
            message_types: List of message types to subscribe to (None for all)
            sender_filter: Filter by sender ID (None for all)
            
        Returns:
            Subscription object or None
        """
        bus = self.get_message_bus()
        if bus:
            subscription = bus.subscribe(
                subscriber_id=self.unique_id,
                callback=callback,
                message_types=message_types,
                sender_filter=sender_filter,
                receiver_filter=self.unique_id  # Receive only messages for this agent
            )
            self._subscriptions.append(subscription)
            
            self.log_action(
                "Subscribed to messages",
                {
                    'types': message_types,
                    'sender_filter': sender_filter
                }
            )
            
            return subscription
        return None
    
    def unsubscribe_all(self):
        """
        Remove all subscriptions for this agent.
        """
        bus = self.get_message_bus()
        if bus:
            for subscription in self._subscriptions:
                bus.unsubscribe(subscription)
            self._subscriptions.clear()
            
            self.log_action("Unsubscribed from all messages")
    
    def find_book_by_title(self, title: str):
        """
        Find a book in the ontology by title.
        
        Args:
            title (str): Book title to search for
            
        Returns:
            Book instance or None
        """
        onto = self.get_ontology()
        if onto:
            return onto.search_one(BookTitle=title)
        return None
    
    def get_all_books(self) -> List:
        """
        Get all books from the ontology.
        
        Returns:
            List of book instances
        """
        onto = self.get_ontology()
        if onto:
            return list(onto.Book.instances())
        return []
    
    def get_books_by_genre(self, genre_name: str) -> List:
        """
        Get all books of a specific genre.
        
        Args:
            genre_name (str): Name of the genre
            
        Returns:
            List of book instances in that genre
        """
        onto = self.get_ontology()
        if not onto:
            return []
        
        books = []
        for book in onto.Book.instances():
            if hasattr(book, 'hasGenre') and book.hasGenre:
                for genre in book.hasGenre:
                    if hasattr(genre, 'GenreName') and genre.GenreName == genre_name:
                        books.append(book)
                        break
        return books
    
    def get_books_in_price_range(self, min_price: float, max_price: float) -> List:
        """
        Get all books within a specific price range.
        
        Args:
            min_price (float): Minimum price
            max_price (float): Maximum price
            
        Returns:
            List of book instances within price range
        """
        onto = self.get_ontology()
        if not onto:
            return []
        
        books = []
        for book in onto.Book.instances():
            if hasattr(book, 'BookPrice'):
                price = book.BookPrice
                if min_price <= price <= max_price:
                    books.append(book)
        return books
    
    def get_books_by_author(self, author_name: str) -> List:
        """
        Get all books by a specific author.
        
        Args:
            author_name (str): Name of the author
            
        Returns:
            List of book instances by that author
        """
        onto = self.get_ontology()
        if not onto:
            return []
        
        books = []
        for book in onto.Book.instances():
            if hasattr(book, 'BookAuthor') and book.BookAuthor == author_name:
                books.append(book)
        return books
    
    def get_low_stock_books(self, threshold: int = 5) -> List:
        """
        Get all books with stock below threshold.
        
        Args:
            threshold (int): Stock level threshold (default: 5)
            
        Returns:
            List of book instances with low stock
        """
        onto = self.get_ontology()
        if not onto:
            return []
        
        books = []
        for book in onto.Book.instances():
            if hasattr(book, 'BookStock'):
                if book.BookStock < threshold:
                    books.append(book)
        return books
    
    def get_customer_by_name(self, customer_name: str):
        """
        Find a customer by name.
        
        Args:
            customer_name (str): Name of the customer
            
        Returns:
            Customer instance or None
        """
        onto = self.get_ontology()
        if not onto:
            return None
        
        for customer in onto.Customer.instances():
            if hasattr(customer, 'CustomerName') and customer.CustomerName == customer_name:
                return customer
        return None
    
    def get_customer_purchases(self, customer) -> List:
        """
        Get all books purchased by a customer.
        
        Args:
            customer: Customer instance
            
        Returns:
            List of book instances purchased by the customer
        """
        books = []
        if hasattr(customer, 'hasPurchased'):
            books = list(customer.hasPurchased) if customer.hasPurchased else []
        return books
    
    def get_total_books_sold(self) -> int:
        """
        Get total number of books sold across all customers.
        
        Returns:
            Integer count of total books sold
        """
        onto = self.get_ontology()
        if not onto:
            return 0
        
        total = 0
        for customer in onto.Customer.instances():
            if hasattr(customer, 'hasPurchased') and customer.hasPurchased:
                total += len(customer.hasPurchased)
        return total
    
    def get_total_revenue(self) -> float:
        """
        Calculate total revenue from all book sales.
        
        Returns:
            Float total revenue
        """
        onto = self.get_ontology()
        if not onto:
            return 0.0
        
        revenue = 0.0
        for customer in onto.Customer.instances():
            if hasattr(customer, 'hasPurchased') and customer.hasPurchased:
                for book in customer.hasPurchased:
                    if hasattr(book, 'BookPrice'):
                        revenue += book.BookPrice
        return revenue
    
    def get_most_popular_genre(self) -> Optional[str]:
        """
        Find the most popular genre based on sales.
        
        Returns:
            Genre name or None
        """
        onto = self.get_ontology()
        if not onto:
            return None
        
        genre_counts = {}
        for customer in onto.Customer.instances():
            if hasattr(customer, 'hasPurchased') and customer.hasPurchased:
                for book in customer.hasPurchased:
                    if hasattr(book, 'hasGenre') and book.hasGenre:
                        for genre in book.hasGenre:
                            if hasattr(genre, 'GenreName'):
                                genre_name = genre.GenreName
                                genre_counts[genre_name] = genre_counts.get(genre_name, 0) + 1
        
        if genre_counts:
            return max(genre_counts, key=genre_counts.get)
        return None
    
    def get_employee_by_name(self, employee_name: str):
        """
        Find an employee by name.
        
        Args:
            employee_name (str): Name of the employee
            
        Returns:
            Employee instance or None
        """
        onto = self.get_ontology()
        if not onto:
            return None
        
        for employee in onto.Employee.instances():
            if hasattr(employee, 'EmployeeName') and employee.EmployeeName == employee_name:
                return employee
        return None
    
    def update_book_stock(self, book, new_stock: int) -> bool:
        """
        Update the stock level of a book.
        
        Args:
            book: Book instance
            new_stock (int): New stock level
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            if hasattr(book, 'BookStock'):
                book.BookStock = new_stock
                self.log_action("Stock Updated", {
                    'book': book.name,
                    'new_stock': new_stock
                })
                return True
        except Exception as e:
            print(f"Error updating stock: {e}")
        return False
    
    def update_book_price(self, book, new_price: float) -> bool:
        """
        Update the price of a book.
        
        Args:
            book: Book instance
            new_price (float): New price
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            if hasattr(book, 'BookPrice'):
                old_price = book.BookPrice
                book.BookPrice = new_price
                self.log_action("Price Updated", {
                    'book': book.name,
                    'old_price': old_price,
                    'new_price': new_price
                })
                return True
        except Exception as e:
            print(f"Error updating price: {e}")
        return False
    
    def add_loyalty_points(self, customer, points: int) -> bool:
        """
        Add loyalty points to a customer.
        
        Args:
            customer: Customer instance
            points (int): Points to add
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            if hasattr(customer, 'LoyaltyPoints'):
                customer.LoyaltyPoints += points
                self.log_action("Loyalty Points Added", {
                    'customer': customer.name,
                    'points_added': points,
                    'total_points': customer.LoyaltyPoints
                })
                return True
        except Exception as e:
            print(f"Error adding loyalty points: {e}")
        return False
    
    def get_high_value_customers(self, min_purchases: int = 3) -> List:
        """
        Get customers who have made minimum number of purchases.
        
        Args:
            min_purchases (int): Minimum number of purchases
            
        Returns:
            List of customer instances
        """
        onto = self.get_ontology()
        if not onto:
            return []
        
        high_value = []
        for customer in onto.Customer.instances():
            if hasattr(customer, 'hasPurchased') and customer.hasPurchased:
                if len(customer.hasPurchased) >= min_purchases:
                    high_value.append(customer)
        return high_value
    
    def calculate_customer_spending(self, customer) -> float:
        """
        Calculate total spending by a customer.
        
        Args:
            customer: Customer instance
            
        Returns:
            Float total spending
        """
        total = 0.0
        if hasattr(customer, 'hasPurchased') and customer.hasPurchased:
            for book in customer.hasPurchased:
                if hasattr(book, 'BookPrice'):
                    total += book.BookPrice
        return total
    
    def get_books_needing_restock(self, threshold: int = 3) -> List[Dict[str, Any]]:
        """
        Get detailed information about books needing restock.
        
        Args:
            threshold (int): Stock level threshold
            
        Returns:
            List of dictionaries with book details
        """
        onto = self.get_ontology()
        if not onto:
            return []
        
        restock_list = []
        for book in onto.Book.instances():
            if hasattr(book, 'BookStock') and book.BookStock < threshold:
                book_info = {
                    'name': book.name,
                    'title': getattr(book, 'BookTitle', 'Unknown'),
                    'current_stock': book.BookStock,
                    'price': getattr(book, 'BookPrice', 0.0),
                    'recommended_order': threshold * 2  # Recommend ordering double the threshold
                }
                restock_list.append(book_info)
        return restock_list
    
    def step(self):
        """
        Execute one step of the agent's behavior.
        Must be implemented by subclasses.
        """
        raise NotImplementedError("Subclasses must implement step()")


class CustomerAgent(BaseBookstoreAgent):
    """
    Customer agent that browses and purchases books.
    
    Behaviors:
    - Browse available books
    - Purchase books based on preferences
    - Build order history
    - Accumulate loyalty points
    """
    
    def __init__(self, model, name: str = None,
                 budget: float = 100.0, preferred_genres: List[str] = None):
        """
        Initialize a customer agent.
        
        Args:
            model: The model instance
            name (str): Customer name
            budget (float): Shopping budget
            preferred_genres (list): List of preferred book genres
        """
        super().__init__(model, name)
        self.budget = budget
        self.initial_budget = budget
        self.preferred_genres = preferred_genres or []
        self.cart = []
        self.purchased_books = []
        self.loyalty_points = 0
        self.total_spent = 0.0  # Track total amount spent
        self.email = f"{self.name.lower().replace(' ', '.')}@example.com"  # Generate email
        self.ontology_customer = None
        self.state = "idle"  # Track customer state: idle, browsing, shopping
        
        # Create or link to ontology customer
        self._initialize_ontology_customer()
    
    def _initialize_ontology_customer(self):
        """Initialize or find customer in ontology."""
        onto = self.get_ontology()
        if onto:
            # Try to find existing customer
            self.ontology_customer = onto.search_one(CustomerName=self.name)
            
            # If not found, create new one
            if not self.ontology_customer:
                with onto:
                    customer_id = f"customer_{self.unique_id}"
                    self.ontology_customer = onto.Customer(customer_id)
                    self.ontology_customer.CustomerName = self.name
                    self.ontology_customer.CustomerEmail = f"{self.name.lower().replace(' ', '.')}@email.com"
                    self.ontology_customer.CustomerPhone = f"+1-555-{random.randint(1000, 9999)}"
                    self.ontology_customer.LoyaltyPoints = self.loyalty_points
    
    def browse_books(self) -> List:
        """
        Browse available books, preferring genres of interest.
        
        Returns:
            List of books to consider purchasing
        """
        all_books = self.get_all_books()
        available_books = [
            book for book in all_books
            if hasattr(book, 'AvailableQuantity') and book.AvailableQuantity > 0
        ]
        
        if not available_books:
            return []
        
        # Prefer books in favorite genres
        if self.preferred_genres:
            preferred_books = []
            for book in available_books:
                if hasattr(book, 'HasGenre'):
                    for genre in book.HasGenre:
                        if hasattr(genre, 'GenreName') and genre.GenreName in self.preferred_genres:
                            preferred_books.append(book)
                            break
            
            if preferred_books:
                return preferred_books
        
        return available_books
    
    def select_book_to_purchase(self) -> Optional[Any]:
        """
        Select a book to purchase based on budget and preferences.
        
        Returns:
            Selected BookAgent or None
        """
        # Get all book agents from the simulation
        available_books = [agent for agent in self.model.schedule.agents 
                          if isinstance(agent, BookAgent) and agent.stock > 0]
        
        if not available_books:
            return None
        
        # Filter by budget
        affordable_books = [
            book for book in available_books
            if book.price <= self.budget
        ]
        
        if not affordable_books:
            self.log_action("No affordable books available", {'budget': self.budget})
            return None
        
        # Filter by genre preference if available
        if self.preferred_genres:
            preferred_books = [
                book for book in affordable_books
                if book.genre in self.preferred_genres
            ]
            if preferred_books:
                affordable_books = preferred_books
        
        # Select randomly from affordable books
        return random.choice(affordable_books)
    
    def purchase_book(self, book) -> bool:
        """
        Purchase a book and update inventory and budget.
        
        Args:
            book: BookAgent instance to purchase
            
        Returns:
            True if purchase successful, False otherwise
        """
        # Check if book is a BookAgent
        if not isinstance(book, BookAgent):
            return False
        
        price = book.price
        
        # Check budget
        if price > self.budget:
            self.log_action("Insufficient budget", {
                'book': book.title,
                'price': price,
                'budget': self.budget
            })
            return False
        
        # Check availability
        if book.stock <= 0:
            self.log_action("Book out of stock", {
                'book': book.title
            })
            return False
        
        # Process purchase using BookAgent's sell method
        if book.sell(1):
            # Update budget and loyalty points
            self.budget -= price
            self.total_spent += price  # Track total spending
            points_earned = int(price)  # 1 point per dollar
            self.loyalty_points += points_earned
            
            # Update ontology customer if exists
            if self.ontology_customer:
                self.ontology_customer.LoyaltyPoints = self.loyalty_points
            
            # Record purchase
            self.purchased_books.append(book)
            
            self.log_action("Purchased book", {
                'book': book.title,
                'isbn': book.isbn,
                'price': price,
                'remaining_budget': self.budget,
                'loyalty_points': self.loyalty_points,
                'new_stock': book.stock
            })
            
            # Publish purchase completion message
            try:
                from ..message_bus import MessageType, MessagePriority
                
                self.publish_message(
                    receiver_id=None,  # Broadcast
                    message_type=MessageType.PURCHASE_COMPLETED,
                    content={
                        'book_id': book.isbn,
                        'book_title': book.title,
                        'customer_id': self.unique_id,
                        'customer_name': self.name,
                        'price': price,
                        'quantity': 1,
                        'new_stock': book.stock
                    },
                    priority=MessagePriority.NORMAL
                )
                
                # Check if stock is low and send alert
                if book.stock <= book.reorder_point:
                    self.publish_message(
                        receiver_id=None,  # Broadcast to employees
                        message_type=MessageType.LOW_STOCK_ALERT,
                        content={
                            'book_id': book.isbn,
                            'book_title': book.title,
                            'current_stock': book.stock,
                            'reorder_level': book.reorder_point
                        },
                        priority=MessagePriority.HIGH
                    )
            except ImportError:
                pass  # Message bus not available
            
            return True
        
        return False
    
    def get_purchase_history(self) -> List[Dict[str, Any]]:
        """
        Get detailed purchase history for this customer.
        
        Returns:
            List of purchase records
        """
        history = []
        onto = self.get_ontology()
        if onto and self.ontology_customer:
            if hasattr(self.ontology_customer, 'hasPurchased'):
                for book in self.ontology_customer.hasPurchased:
                    history.append({
                        'title': getattr(book, 'BookTitle', 'Unknown'),
                        'price': getattr(book, 'BookPrice', 0.0),
                        'genre': getattr(book, 'hasGenre', ['Unknown'])[0].GenreName if hasattr(book, 'hasGenre') and book.hasGenre else 'Unknown'
                    })
        return history
    
    def recommend_books(self, count: int = 3) -> List:
        """
        Get book recommendations based on purchase history and preferences.
        
        Args:
            count (int): Number of recommendations to return
            
        Returns:
            List of recommended BookAgent instances
        """
        # Get genres from purchase history
        purchased_genres = set()
        if self.ontology_customer and hasattr(self.ontology_customer, 'hasPurchased'):
            for book in self.ontology_customer.hasPurchased:
                if hasattr(book, 'hasGenre') and book.hasGenre:
                    for genre in book.hasGenre:
                        if hasattr(genre, 'GenreName'):
                            purchased_genres.add(genre.GenreName)
        
        # Combine with preferred genres
        all_preferred = purchased_genres.union(set(self.preferred_genres))
        
        # Find books in those genres that haven't been purchased
        all_books = [agent for agent in self.model.schedule.agents 
                    if isinstance(agent, BookAgent) and agent.stock > 0]
        
        recommendations = []
        for book in all_books:
            if book.genre in all_preferred:
                # Check if not already purchased
                already_purchased = False
                if self.ontology_customer and hasattr(self.ontology_customer, 'hasPurchased'):
                    for purchased in self.ontology_customer.hasPurchased:
                        if hasattr(purchased, 'BookTitle') and purchased.BookTitle == book.title:
                            already_purchased = True
                            break
                
                if not already_purchased and book.price <= self.budget:
                    recommendations.append(book)
        
        # Return top recommendations
        return recommendations[:count]
    
    def calculate_loyalty_tier(self) -> str:
        """
        Calculate customer loyalty tier based on purchases and points.
        
        Returns:
            Loyalty tier name (Bronze/Silver/Gold/Platinum)
        """
        if self.loyalty_points >= 500:
            return "Platinum"
        elif self.loyalty_points >= 300:
            return "Gold"
        elif self.loyalty_points >= 100:
            return "Silver"
        else:
            return "Bronze"
    
    def should_purchase_now(self, book) -> bool:
        """
        Decide whether to purchase a book based on multiple factors.
        
        Args:
            book: BookAgent instance
            
        Returns:
            Boolean decision
        """
        # Budget check
        if book.price > self.budget:
            return False
        
        # Genre preference check (80% weight)
        if book.genre in self.preferred_genres:
            genre_match = True
        else:
            genre_match = random.random() < 0.3  # 30% chance to buy outside preferences
        
        # Price attractiveness check
        if book.price < 15.0:
            price_attractive = True
        elif book.price < 25.0:
            price_attractive = random.random() < 0.7
        else:
            price_attractive = random.random() < 0.4
        
        # Combine factors
        return genre_match and price_attractive
    
    def get_spending_summary(self) -> Dict[str, Any]:
        """
        Get a summary of spending behavior.
        
        Returns:
            Dictionary with spending statistics
        """
        total_spent = self.initial_budget - self.budget
        purchase_count = len(self.purchases_made)
        
        return {
            'total_spent': total_spent,
            'purchase_count': purchase_count,
            'average_purchase': total_spent / purchase_count if purchase_count > 0 else 0,
            'remaining_budget': self.budget,
            'loyalty_points': self.loyalty_points,
            'loyalty_tier': self.calculate_loyalty_tier()
        }
    
    def step(self):
        """
        Execute one step of customer behavior.
        
        Customers will:
        1. Browse available books
        2. Select a book to purchase
        3. Make a purchase if budget allows
        """
        if not self.active or self.budget < 5.0:  # Minimum price threshold
            self.state = "idle"
            return
        
        # Set state to browsing
        self.state = "browsing"
        
        # Randomly decide whether to shop this step (80% chance)
        if random.random() < 0.8:
            book = self.select_book_to_purchase()
            if book:
                self.state = "shopping"  # Change to shopping when purchasing
                self.purchase_book(book)
            else:
                self.state = "idle"  # No suitable books found
        else:
            self.state = "idle"  # Not shopping this step


class EmployeeAgent(BaseBookstoreAgent):
    """
    Employee agent that manages inventory and restocks books.
    
    Behaviors:
    - Monitor inventory levels
    - Restock books that fall below threshold
    - Process customer orders
    - Assist with store operations
    """
    
    def __init__(self, model, name: str = None,
                 position: str = "Sales Associate", restock_threshold: int = 10):
        """
        Initialize an employee agent.
        
        Args:
            model: The model instance
            name (str): Employee name
            position (str): Job position
            restock_threshold (int): Inventory level that triggers restocking
        """
        super().__init__(model, name)
        self.position = position
        self.restock_threshold = restock_threshold
        self.books_restocked = 0
        self.ontology_employee = None
        self.restock_queue = []  # Queue of books to restock
        self.state = "idle"  # Track employee state: idle, restocking, assisting
        
        # Create or link to ontology employee
        self._initialize_ontology_employee()
        
        # Subscribe to inventory alerts
        self._subscribe_to_inventory_alerts()
    
    def _subscribe_to_inventory_alerts(self):
        """Subscribe to low stock and restock request messages."""
        try:
            from ..message_bus import MessageType
            
            def handle_inventory_alert(message):
                """Handle incoming inventory alert messages."""
                content = message.content
                self.log_action("Received inventory alert", {
                    'type': message.message_type,
                    'content': content
                })
                
                # Add book to restock queue if not already there
                book_id = content.get('book_id')
                if book_id and book_id not in [b.get('book_id') for b in self.restock_queue]:
                    self.restock_queue.append(content)
            
            # Subscribe to low stock and restock request messages
            self.subscribe_to_messages(
                callback=handle_inventory_alert,
                message_types=[
                    MessageType.LOW_STOCK_ALERT.value,
                    MessageType.RESTOCK_REQUEST.value
                ]
            )
        except ImportError:
            pass  # Message bus not available
    
    def _initialize_ontology_employee(self):
        """Initialize or find employee in ontology."""
        onto = self.get_ontology()
        if onto:
            # Try to find existing employee
            self.ontology_employee = onto.search_one(EmployeeName=self.name)
            
            # If not found, create new one
            if not self.ontology_employee:
                with onto:
                    employee_id = f"emp_{self.unique_id:03d}"
                    self.ontology_employee = onto.Employee(employee_id)
                    self.ontology_employee.EmployeeName = self.name
                    self.ontology_employee.EmployeeID = f"EMP{self.unique_id:03d}"
                    self.ontology_employee.Position = self.position
                    self.ontology_employee.Salary = 35000.0 if self.position == "Sales Associate" else 50000.0
    
    def check_inventory(self) -> List:
        """
        Check inventory for books below restock threshold.
        
        Returns:
            List of BookAgents needing restocking
        """
        # Get all book agents from the simulation
        all_books = [agent for agent in self.model.schedule.agents 
                    if isinstance(agent, BookAgent)]
        
        low_stock_books = []
        
        for book in all_books:
            if book.stock <= self.restock_threshold:
                low_stock_books.append(book)
        
        return low_stock_books
    
    def restock_book(self, book, quantity: int = 10) -> bool:
        """
        Restock a book by adding inventory.
        
        Args:
            book: BookAgent instance to restock
            quantity (int): Number of units to add (default: 10)
            
        Returns:
            True if restocking successful, False otherwise
        """
        if not isinstance(book, BookAgent):
            return False
        
        old_stock = book.stock
        book.restock(quantity)
        
        self.books_restocked += 1
        
        # Update ontology if available
        self._update_book_ontology(book)
        
        self.log_action("Restocked book", {
            'book': book.title,
            'isbn': book.isbn,
            'quantity_added': quantity,
            'old_stock': old_stock,
            'new_stock': book.stock
        })
        
        # Publish restock completion message
        try:
            from ..message_bus import MessageType, MessagePriority
            
            self.publish_message(
                receiver_id=None,  # Broadcast
                message_type=MessageType.RESTOCK_COMPLETED,
                content={
                    'book_id': book.isbn,
                    'book_title': book.title,
                    'employee_id': self.unique_id,
                    'employee_name': self.name,
                    'quantity_added': quantity,
                    'old_stock': old_stock,
                    'new_stock': book.stock
                },
                priority=MessagePriority.NORMAL
            )
        except ImportError:
            pass  # Message bus not available
        
        return True
    
    def _update_book_ontology(self, book):
        """Update the book's ontology representation after restocking."""
        onto = self.get_ontology()
        if onto and hasattr(book, 'ontology_book') and book.ontology_book:
            try:
                with onto:
                    book.ontology_book.AvailableQuantity = book.stock
                    # Clear NeedsRestock flag if stock is above reorder point
                    if book.stock > book.reorder_point:
                        if hasattr(book.ontology_book, 'NeedsRestock'):
                            book.ontology_book.NeedsRestock = False
                        if hasattr(book.ontology_book, 'OutOfStock'):
                            book.ontology_book.OutOfStock = False
            except Exception as e:
                logger.warning(f"Failed to update book ontology: {e}")
    
    def step(self):
        """
        Execute one step of employee behavior.
        
        Employees will:
        1. Check inventory levels
        2. Restock books that are low in stock
        """
        if not self.active:
            self.state = "idle"
            return
        
        # Check for low stock books
        low_stock_books = self.check_inventory()
        
        if low_stock_books:
            # Restock one book per step (realistic constraint)
            self.state = "restocking"
            book_to_restock = random.choice(low_stock_books)
            self.restock_book(book_to_restock)
        else:
            self.state = "idle"
    
    def get_inventory_report(self) -> Dict[str, Any]:
        """
        Generate a comprehensive inventory report.
        
        Returns:
            Dictionary with inventory statistics
        """
        all_books = [agent for agent in self.model.schedule.agents 
                    if isinstance(agent, BookAgent)]
        
        total_stock = sum(book.stock for book in all_books)
        low_stock_count = len([b for b in all_books if b.stock <= self.restock_threshold])
        out_of_stock = len([b for b in all_books if b.stock == 0])
        
        return {
            'total_books': len(all_books),
            'total_stock': total_stock,
            'low_stock_count': low_stock_count,
            'out_of_stock': out_of_stock,
            'average_stock': total_stock / len(all_books) if all_books else 0
        }
    
    def prioritize_restocking(self) -> List:
        """
        Create a prioritized list of books to restock based on:
        - Stock level (lower = higher priority)
        - Sales velocity (higher = higher priority)
        
        Returns:
            List of BookAgent instances sorted by priority
        """
        low_stock_books = self.check_inventory()
        
        # Sort by stock level (ascending) and sales count (descending)
        sorted_books = sorted(
            low_stock_books,
            key=lambda b: (b.stock, -b.sales_count)
        )
        
        return sorted_books
    
    def bulk_restock(self, max_books: int = 5) -> int:
        """
        Restock multiple books in one operation.
        
        Args:
            max_books (int): Maximum number of books to restock
            
        Returns:
            Number of books restocked
        """
        priority_list = self.prioritize_restocking()
        restocked_count = 0
        
        for book in priority_list[:max_books]:
            if self.restock_book(book):
                restocked_count += 1
        
        self.log_action("Bulk Restock", {
            'books_restocked': restocked_count,
            'employee': self.name
        })
        
        return restocked_count


class ManagerAgent(EmployeeAgent):
    """
    Manager agent with advanced decision-making capabilities.
    Extends EmployeeAgent with strategic operations.
    """
    
    def __init__(self, model, name: str = None):
        super().__init__(model, name, position="Store Manager")
        self.decisions_log = []
        self.performance_metrics = {
            'restocks_approved': 0,
            'price_adjustments': 0,
            'promotions_created': 0
        }
    
    def analyze_sales_trends(self) -> Dict[str, Any]:
        """
        Analyze sales trends across all books.
        
        Returns:
            Dictionary with sales analytics
        """
        all_books = [agent for agent in self.model.schedule.agents 
                    if isinstance(agent, BookAgent)]
        
        if not all_books:
            return {}
        
        total_sales = sum(book.sales_count for book in all_books)
        total_revenue = sum(book.total_revenue for book in all_books)
        
        # Find best sellers
        best_sellers = sorted(all_books, key=lambda b: b.sales_count, reverse=True)[:5]
        worst_sellers = sorted(all_books, key=lambda b: b.sales_count)[:5]
        
        # Genre analysis
        genre_sales = {}
        for book in all_books:
            genre_sales[book.genre] = genre_sales.get(book.genre, 0) + book.sales_count
        
        return {
            'total_sales': total_sales,
            'total_revenue': total_revenue,
            'average_price': total_revenue / total_sales if total_sales > 0 else 0,
            'best_sellers': [b.title for b in best_sellers],
            'worst_sellers': [b.title for b in worst_sellers],
            'genre_performance': genre_sales
        }
    
    def suggest_price_adjustment(self, book) -> Optional[float]:
        """
        Suggest price adjustment based on sales performance.
        
        Args:
            book: BookAgent instance
            
        Returns:
            Suggested new price or None
        """
        # If book is selling well (high sales), slightly increase price
        if book.sales_count > 10:
            new_price = book.price * 1.1  # 10% increase
            return round(new_price, 2)
        
        # If book is not selling (low sales), decrease price
        elif book.sales_count < 2 and self.model.schedule.steps > 20:
            new_price = book.price * 0.9  # 10% decrease
            return round(new_price, 2)
        
        return None
    
    def make_strategic_decision(self) -> str:
        """
        Make a strategic business decision based on current state.
        
        Returns:
            Description of the decision made
        """
        trends = self.analyze_sales_trends()
        
        # Decide on actions based on performance
        if trends.get('total_revenue', 0) < 500:
            decision = "Implement promotional pricing strategy"
            self.performance_metrics['promotions_created'] += 1
        elif len(self.check_inventory()) > 5:
            decision = "Approve bulk restocking operation"
            self.bulk_restock(max_books=3)
            self.performance_metrics['restocks_approved'] += 1
        else:
            decision = "Monitor current operations"
        
        self.decisions_log.append({
            'step': self.model.schedule.steps,
            'decision': decision,
            'metrics': trends
        })
        
        return decision



class BookAgent(BaseBookstoreAgent):
    """
    Book agent representing an individual book in the bookstore inventory.
    
    Books are now agents that can track their own state (stock, sales, revenue)
    and potentially interact with the system.
    """
    
    def __init__(self, model, isbn: str, title: str, author: str, 
                 genre: str, price: float, initial_stock: int = 10):
        """
        Initialize a book agent.
        
        Args:
            model: The simulation model
            isbn (str): ISBN number
            title (str): Book title
            author (str): Author name
            genre (str): Book genre
            price (float): Book price
            initial_stock (int): Initial stock quantity
        """
        super().__init__(model, name=title)
        self.isbn = isbn
        self.title = title
        self.author = author
        self.genre = genre
        self.price = float(price)
        self.stock = int(initial_stock)
        self.initial_stock = int(initial_stock)  # Track initial stock
        self.total_restocked = 0  # Track total units restocked
        self.sales_count = 0
        self.total_revenue = 0.0
        self.reorder_point = 5  # Trigger restock when stock falls below this
        self.ontology_book = None  # Link to ontology Book instance
        
        # Link to ontology if available
        self._link_to_ontology()
    
    def _link_to_ontology(self):
        """Link this book agent to its ontology representation."""
        onto = self.get_ontology()
        if onto:
            # Try to find existing book by ISBN
            self.ontology_book = onto.search_one(ISBN=self.isbn)
            
            # If not found, this book might not be in the ontology yet
            # It will be created by the simulation initialization
            if self.ontology_book:
                # Sync initial values
                with onto:
                    self.ontology_book.AvailableQuantity = self.stock
                    if hasattr(self.ontology_book, 'ReorderLevel'):
                        self.reorder_point = self.ontology_book.ReorderLevel
        
    def step(self):
        """
        Book agent step - monitor stock levels and log status.
        """
        if not self.active:
            return
            
        # Check if stock is low
        if self.stock < self.reorder_point and self.stock > 0:
            self.log_action("low_stock_alert", {
                "isbn": self.isbn,
                "title": self.title,
                "current_stock": self.stock,
                "reorder_point": self.reorder_point
            })
            
            # Publish low stock message for employees
            if hasattr(self.model, 'message_bus'):
                self.publish_message(
                    topic="inventory.low_stock",
                    content={
                        "isbn": self.isbn,
                        "title": self.title,
                        "stock": self.stock,
                        "urgency": "high" if self.stock <= 2 else "medium"
                    }
                )
        
        # Check if out of stock
        elif self.stock == 0:
            self.log_action("out_of_stock", {
                "isbn": self.isbn,
                "title": self.title
            })
    
    def sell(self, quantity: int = 1) -> bool:
        """
        Sell a book (reduce stock, increase sales).
        
        Args:
            quantity (int): Number of books to sell
            
        Returns:
            bool: True if sale successful, False if insufficient stock
        """
        if self.stock >= quantity:
            self.stock -= quantity
            self.sales_count += quantity
            revenue = self.price * quantity
            self.total_revenue += revenue
            
            # Update ontology if available
            onto = self.get_ontology()
            if onto and self.ontology_book:
                try:
                    with onto:
                        self.ontology_book.AvailableQuantity = self.stock
                        # Set flags based on stock level
                        if self.stock == 0:
                            if hasattr(self.ontology_book, 'OutOfStock'):
                                self.ontology_book.OutOfStock = True
                        elif self.stock <= self.reorder_point:
                            if hasattr(self.ontology_book, 'NeedsRestock'):
                                self.ontology_book.NeedsRestock = True
                except Exception as e:
                    logger.warning(f"Failed to update ontology during sale: {e}")
            
            self.log_action("sale", {
                "isbn": self.isbn,
                "title": self.title,
                "quantity": quantity,
                "revenue": revenue,
                "remaining_stock": self.stock
            })
            
            return True
        return False
    
    def restock(self, quantity: int) -> None:
        """
        Restock the book.
        
        Args:
            quantity (int): Number of books to add to stock
        """
        self.stock += quantity
        self.total_restocked += quantity  # Track total restocked
        
        # Update ontology if available
        onto = self.get_ontology()
        if onto and self.ontology_book:
            try:
                with onto:
                    self.ontology_book.AvailableQuantity = self.stock
                    # Clear flags if stock is restored
                    if self.stock > self.reorder_point:
                        if hasattr(self.ontology_book, 'NeedsRestock'):
                            self.ontology_book.NeedsRestock = False
                        if hasattr(self.ontology_book, 'OutOfStock'):
                            self.ontology_book.OutOfStock = False
            except Exception as e:
                logger.warning(f"Failed to update ontology during restock: {e}")
        
        self.log_action("restock", {
            "isbn": self.isbn,
            "title": self.title,
            "quantity": quantity,
            "new_stock": self.stock
        })
    
    def get_status(self) -> str:
        """Get the current stock status."""
        if self.stock == 0:
            return "out_of_stock"
        elif self.stock < self.reorder_point:
            return "low_stock"
        else:
            return "in_stock"
    
    def __repr__(self):
        return f"BookAgent(isbn={self.isbn}, title='{self.title}', stock={self.stock})"


# Utility functions for agent creation
def create_customer_agents(model, count: int = 5, budget_range: tuple = (50, 200)) -> List[CustomerAgent]:
    """
    Create multiple customer agents with varied attributes.
    
    Args:
        model: The simulation model
        count (int): Number of customers to create
        budget_range (tuple): (min, max) budget range
        
    Returns:
        List of CustomerAgent instances
    """
    customers = []
    names = ["Alice Johnson", "Bob Williams", "Carol Davis", "David Miller", 
             "Emma Wilson", "Frank Moore", "Grace Taylor", "Henry Anderson"]
    
    genre_preferences = [
        ["Fiction", "Mystery"],
        ["Science Fiction"],
        ["Fiction"],
        ["Mystery", "Science Fiction"],
        ["Fiction", "Science Fiction"],
        ["Mystery"],
        ["Science Fiction", "Fiction"],
        ["Fiction"]
    ]
    
    for i in range(count):
        name = names[i % len(names)]
        budget = random.uniform(*budget_range)
        preferences = genre_preferences[i % len(genre_preferences)]
        
        customer = CustomerAgent(
            model=model,
            name=f"{name}_{i}" if i >= len(names) else name,
            budget=budget,
            preferred_genres=preferences
        )
        customers.append(customer)
    
    return customers


def create_employee_agents(model, count: int = 2) -> List[EmployeeAgent]:
    """
    Create multiple employee agents.
    
    Args:
        model: The simulation model
        count (int): Number of employees to create
        
    Returns:
        List of EmployeeAgent instances
    """
    employees = []
    names = ["Theekshana Dissanayake", "Vishva Sen", "Vinusha Rathnayake", "Dasindu Bandaranayake"]
    
    for i in range(count):
        name = names[i % len(names)]
        
        employee = EmployeeAgent(
            model=model,
            name=f"{name}_{i}" if i >= len(names) else name,
            position="Sales Associate",
            restock_threshold=5  # Match book reorder_point
        )
        employees.append(employee)
    
    return employees


def create_book_agents(model, count: int = 20) -> List[BookAgent]:
    """
    Create multiple book agents with varied attributes.
    
    Args:
        model: The simulation model
        count (int): Number of books to create
        
    Returns:
        List of BookAgent instances
    """
    books = []
    
    # Sample book data
    book_data = [
        {"title": "The Great Gatsby", "author": "F. Scott Fitzgerald", "genre": "Fiction", "price": 12.99},
        {"title": "1984", "author": "George Orwell", "genre": "Fiction", "price": 14.99},
        {"title": "To Kill a Mockingbird", "author": "Harper Lee", "genre": "Fiction", "price": 13.99},
        {"title": "Pride and Prejudice", "author": "Jane Austen", "genre": "Fiction", "price": 11.99},
        {"title": "The Catcher in the Rye", "author": "J.D. Salinger", "genre": "Fiction", "price": 12.99},
        {"title": "Harry Potter and the Sorcerer's Stone", "author": "J.K. Rowling", "genre": "Fiction", "price": 15.99},
        {"title": "The Hobbit", "author": "J.R.R. Tolkien", "genre": "Fiction", "price": 16.99},
        {"title": "Dune", "author": "Frank Herbert", "genre": "Science Fiction", "price": 18.99},
        {"title": "Foundation", "author": "Isaac Asimov", "genre": "Science Fiction", "price": 15.99},
        {"title": "Neuromancer", "author": "William Gibson", "genre": "Science Fiction", "price": 14.99},
        {"title": "The Martian", "author": "Andy Weir", "genre": "Science Fiction", "price": 16.99},
        {"title": "Ender's Game", "author": "Orson Scott Card", "genre": "Science Fiction", "price": 15.99},
        {"title": "Sherlock Holmes", "author": "Arthur Conan Doyle", "genre": "Mystery", "price": 13.99},
        {"title": "The Girl with the Dragon Tattoo", "author": "Stieg Larsson", "genre": "Mystery", "price": 17.99},
        {"title": "Gone Girl", "author": "Gillian Flynn", "genre": "Mystery", "price": 15.99},
        {"title": "The Da Vinci Code", "author": "Dan Brown", "genre": "Mystery", "price": 16.99},
        {"title": "Big Little Lies", "author": "Liane Moriarty", "genre": "Mystery", "price": 14.99},
        {"title": "The Silent Patient", "author": "Alex Michaelides", "genre": "Mystery", "price": 15.99},
        {"title": "And Then There Were None", "author": "Agatha Christie", "genre": "Mystery", "price": 12.99},
        {"title": "The Hound of the Baskervilles", "author": "Arthur Conan Doyle", "genre": "Mystery", "price": 11.99}
    ]
    
    for i in range(min(count, len(book_data))):
        book_info = book_data[i]
        book = BookAgent(
            model=model,
            isbn=f"ISBN-{1000+i}",
            title=book_info["title"],
            author=book_info["author"],
            genre=book_info["genre"],
            price=book_info["price"],
            initial_stock=random.randint(5, 20)  # Random initial stock
        )
        books.append(book)
    
    return books


if __name__ == "__main__":
    print("Agent classes module - Bookstore Multi-Agent System")
    print("Available agents: CustomerAgent, EmployeeAgent, BookAgent")
