"""
Ontology Definition Module
This module handles the creation and management of the bookstore ontology using Owlready2.

The ontology defines:
- Core classes: Book, Customer, Employee, Order, Inventory, Author, Genre, Bookstore
- Object properties: HasAuthor, HasGenre, Purchases, WorksAt, HasOrder, ManagesInventory
- Data properties: AvailableQuantity, HasPrice, CustomerName, ISBN, etc.
"""

from owlready2 import *
import os
from datetime import datetime
from typing import Optional, List


# Global ontology instance
bookstore_onto = None


def create_ontology(iri="http://www.bookstore.com/ontology#"):
    """
    Create and define the bookstore ontology with all classes and properties.
    
    Args:
        iri (str): The IRI (Internationalized Resource Identifier) for the ontology
        
    Returns:
        Ontology: The created ontology object with all classes and properties defined
    """
    global bookstore_onto
    
    # Create ontology
    bookstore_onto = get_ontology(iri)
    
    with bookstore_onto:
        # ========== Define Classes ==========
        
        class Author(Thing):
            """Represents a book author."""
            pass
        
        class Genre(Thing):
            """Represents a book genre/category."""
            pass
        
        class Book(Thing):
            """Represents a book in the bookstore."""
            pass
        
        class Customer(Thing):
            """Represents a customer of the bookstore."""
            pass
        
        class Employee(Thing):
            """Represents an employee working at the bookstore."""
            pass
        
        class Order(Thing):
            """Represents a customer order."""
            pass
        
        class Inventory(Thing):
            """Represents the inventory management system."""
            pass
        
        class Bookstore(Thing):
            """Represents a bookstore location."""
            pass
        
        # ========== Define Object Properties ==========
        
        class HasAuthor(ObjectProperty):
            """Relates a book to its author(s)."""
            domain = [Book]
            range = [Author]
        
        class HasGenre(ObjectProperty):
            """Relates a book to its genre(s)."""
            domain = [Book]
            range = [Genre]
        
        class Purchases(ObjectProperty):
            """Relates a customer to their orders."""
            domain = [Customer]
            range = [Order]
        
        class WorksAt(ObjectProperty):
            """Relates an employee to the bookstore they work at."""
            domain = [Employee]
            range = [Bookstore]
        
        class HasOrder(ObjectProperty):
            """Relates an order to the books in it."""
            domain = [Order]
            range = [Book]
        
        class ManagesInventory(ObjectProperty):
            """Relates a bookstore to its inventory."""
            domain = [Bookstore]
            range = [Inventory]
        
        class ContainsBook(ObjectProperty):
            """Relates inventory to books it contains."""
            domain = [Inventory]
            range = [Book]
        
        class PlacedBy(ObjectProperty):
            """Relates an order to the customer who placed it."""
            domain = [Order]
            range = [Customer]
        
        class ProcessedBy(ObjectProperty):
            """Relates an order to the employee who processed it."""
            domain = [Order]
            range = [Employee]
        
        # ========== Define Data Properties ==========
        
        # Book properties
        class ISBN(DataProperty, FunctionalProperty):
            """Book ISBN number."""
            domain = [Book]
            range = [str]
        
        class BookTitle(DataProperty, FunctionalProperty):
            """Book title."""
            domain = [Book]
            range = [str]
        
        class HasPrice(DataProperty, FunctionalProperty):
            """Book price."""
            domain = [Book]
            range = [float]
        
        class PublicationYear(DataProperty, FunctionalProperty):
            """Year of publication."""
            domain = [Book]
            range = [int]
        
        class Publisher(DataProperty, FunctionalProperty):
            """Book publisher."""
            domain = [Book]
            range = [str]
        
        # Inventory properties
        class AvailableQuantity(DataProperty, FunctionalProperty):
            """Available quantity of a book in inventory."""
            domain = [Book]
            range = [int]
        
        class ReorderLevel(DataProperty, FunctionalProperty):
            """Minimum quantity before reorder is needed."""
            domain = [Book]
            range = [int]
        
        # Customer properties
        class CustomerName(DataProperty, FunctionalProperty):
            """Customer's full name."""
            domain = [Customer]
            range = [str]
        
        class CustomerEmail(DataProperty, FunctionalProperty):
            """Customer's email address."""
            domain = [Customer]
            range = [str]
        
        class CustomerPhone(DataProperty, FunctionalProperty):
            """Customer's phone number."""
            domain = [Customer]
            range = [str]
        
        class LoyaltyPoints(DataProperty, FunctionalProperty):
            """Customer's loyalty points."""
            domain = [Customer]
            range = [int]
        
        # Employee properties
        class EmployeeName(DataProperty, FunctionalProperty):
            """Employee's full name."""
            domain = [Employee]
            range = [str]
        
        class EmployeeID(DataProperty, FunctionalProperty):
            """Employee's unique ID."""
            domain = [Employee]
            range = [str]
        
        class Position(DataProperty, FunctionalProperty):
            """Employee's position/role."""
            domain = [Employee]
            range = [str]
        
        class Salary(DataProperty, FunctionalProperty):
            """Employee's salary."""
            domain = [Employee]
            range = [float]
        
        # Order properties
        class OrderID(DataProperty, FunctionalProperty):
            """Unique order identifier."""
            domain = [Order]
            range = [str]
        
        class OrderDate(DataProperty, FunctionalProperty):
            """Date when order was placed."""
            domain = [Order]
            range = [str]
        
        class TotalAmount(DataProperty, FunctionalProperty):
            """Total amount of the order."""
            domain = [Order]
            range = [float]
        
        class OrderStatus(DataProperty, FunctionalProperty):
            """Status of the order (pending, completed, cancelled)."""
            domain = [Order]
            range = [str]
        
        # Author properties
        class AuthorName(DataProperty, FunctionalProperty):
            """Author's full name."""
            domain = [Author]
            range = [str]
        
        class Nationality(DataProperty, FunctionalProperty):
            """Author's nationality."""
            domain = [Author]
            range = [str]
        
        # Genre properties
        class GenreName(DataProperty, FunctionalProperty):
            """Genre name."""
            domain = [Genre]
            range = [str]
        
        # Bookstore properties
        class StoreName(DataProperty, FunctionalProperty):
            """Bookstore name."""
            domain = [Bookstore]
            range = [str]
        
        class StoreLocation(DataProperty, FunctionalProperty):
            """Bookstore physical location."""
            domain = [Bookstore]
            range = [str]
        
        class StorePhone(DataProperty, FunctionalProperty):
            """Bookstore phone number."""
            domain = [Bookstore]
            range = [str]
    
    return bookstore_onto


def load_ontology(file_path: str) -> Ontology:
    """
    Load an existing ontology from a file.
    
    Args:
        file_path (str): Path to the ontology file (.owl or .rdf)
        
    Returns:
        Ontology: The loaded ontology object
        
    Raises:
        FileNotFoundError: If the ontology file doesn't exist
    """
    global bookstore_onto
    
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Ontology file not found: {file_path}")
    
    # Load the ontology
    bookstore_onto = get_ontology(f"file://{os.path.abspath(file_path)}").load()
    
    return bookstore_onto


def save_ontology(ontology: Optional[Ontology] = None, file_path: str = "bookstore_ontology.owl"):
    """
    Save the ontology to a file.
    
    Args:
        ontology (Ontology, optional): The ontology object to save. If None, uses global ontology.
        file_path (str): Path where the ontology will be saved (default: bookstore_ontology.owl)
    """
    global bookstore_onto
    
    onto_to_save = ontology if ontology is not None else bookstore_onto
    
    if onto_to_save is None:
        raise ValueError("No ontology to save. Create an ontology first using create_ontology().")
    
    # Ensure directory exists
    directory = os.path.dirname(file_path)
    if directory and not os.path.exists(directory):
        os.makedirs(directory)
    
    # Save the ontology
    onto_to_save.save(file=file_path, format="rdfxml")
    print(f"Ontology saved successfully to: {file_path}")


def get_ontology_instance() -> Optional[Ontology]:
    """
    Get the current ontology instance.
    
    Returns:
        Ontology: The current ontology instance or None if not created
    """
    return bookstore_onto


def create_sample_data():
    """
    Create sample instances for testing the ontology.
    
    Returns:
        dict: Dictionary containing created instances
    """
    global bookstore_onto
    
    if bookstore_onto is None:
        raise ValueError("Ontology not created. Call create_ontology() first.")
    
    with bookstore_onto:
        # Create Genres
        fiction = bookstore_onto.Genre("fiction")
        fiction.GenreName = "Fiction"
        
        scifi = bookstore_onto.Genre("science_fiction")
        scifi.GenreName = "Science Fiction"
        
        mystery = bookstore_onto.Genre("mystery")
        mystery.GenreName = "Mystery"
        
        # Create Authors
        author1 = bookstore_onto.Author("george_orwell")
        author1.AuthorName = "George Orwell"
        author1.Nationality = "British"
        
        author2 = bookstore_onto.Author("isaac_asimov")
        author2.AuthorName = "Isaac Asimov"
        author2.Nationality = "American"
        
        author3 = bookstore_onto.Author("agatha_christie")
        author3.AuthorName = "Agatha Christie"
        author3.Nationality = "British"
        
        # Create Books
        book1 = bookstore_onto.Book("book_1984")
        book1.BookTitle = "1984"
        book1.ISBN = "978-0451524935"
        book1.HasPrice = 15.99
        book1.PublicationYear = 1949
        book1.Publisher = "Signet Classic"
        book1.AvailableQuantity = 50
        book1.ReorderLevel = 10
        book1.HasAuthor = [author1]
        book1.HasGenre = [fiction]
        
        book2 = bookstore_onto.Book("book_foundation")
        book2.BookTitle = "Foundation"
        book2.ISBN = "978-0553293357"
        book2.HasPrice = 18.99
        book2.PublicationYear = 1951
        book2.Publisher = "Spectra"
        book2.AvailableQuantity = 30
        book2.ReorderLevel = 10
        book2.HasAuthor = [author2]
        book2.HasGenre = [scifi]
        
        book3 = bookstore_onto.Book("book_murder_orient")
        book3.BookTitle = "Murder on the Orient Express"
        book3.ISBN = "978-0062693662"
        book3.HasPrice = 14.99
        book3.PublicationYear = 1934
        book3.Publisher = "William Morrow"
        book3.AvailableQuantity = 25
        book3.ReorderLevel = 8
        book3.HasAuthor = [author3]
        book3.HasGenre = [mystery, fiction]
        
        # Create Bookstore
        store = bookstore_onto.Bookstore("main_store")
        store.StoreName = "The Reading Corner"
        store.StoreLocation = "123 Main Street, New York, NY"
        store.StorePhone = "+1-555-0123"
        
        # Create Inventory
        inventory = bookstore_onto.Inventory("main_inventory")
        inventory.ContainsBook = [book1, book2, book3]
        store.ManagesInventory = [inventory]
        
        # Create Employees
        employee1 = bookstore_onto.Employee("emp_001")
        employee1.EmployeeName = "John Smith"
        employee1.EmployeeID = "EMP001"
        employee1.Position = "Manager"
        employee1.Salary = 50000.0
        employee1.WorksAt = [store]
        
        employee2 = bookstore_onto.Employee("emp_002")
        employee2.EmployeeName = "Jane Doe"
        employee2.EmployeeID = "EMP002"
        employee2.Position = "Sales Associate"
        employee2.Salary = 35000.0
        employee2.WorksAt = [store]
        
        # Create Customers
        customer1 = bookstore_onto.Customer("customer_001")
        customer1.CustomerName = "Alice Johnson"
        customer1.CustomerEmail = "alice.j@email.com"
        customer1.CustomerPhone = "+1-555-1111"
        customer1.LoyaltyPoints = 150
        
        customer2 = bookstore_onto.Customer("customer_002")
        customer2.CustomerName = "Bob Williams"
        customer2.CustomerEmail = "bob.w@email.com"
        customer2.CustomerPhone = "+1-555-2222"
        customer2.LoyaltyPoints = 200
        
        # Create Orders
        order1 = bookstore_onto.Order("order_001")
        order1.OrderID = "ORD001"
        order1.OrderDate = "2025-10-01"
        order1.TotalAmount = 30.98
        order1.OrderStatus = "completed"
        order1.HasOrder = [book1, book2]
        order1.PlacedBy = [customer1]
        order1.ProcessedBy = [employee2]
        customer1.Purchases = [order1]
        
        order2 = bookstore_onto.Order("order_002")
        order2.OrderID = "ORD002"
        order2.OrderDate = "2025-10-05"
        order2.TotalAmount = 14.99
        order2.OrderStatus = "pending"
        order2.HasOrder = [book3]
        order2.PlacedBy = [customer2]
        order2.ProcessedBy = [employee2]
        customer2.Purchases = [order2]
    
    return {
        "books": [book1, book2, book3],
        "authors": [author1, author2, author3],
        "genres": [fiction, scifi, mystery],
        "customers": [customer1, customer2],
        "employees": [employee1, employee2],
        "orders": [order1, order2],
        "store": store,
        "inventory": inventory
    }


def query_books_by_genre(genre_name: str) -> List:
    """
    Query books by genre name.
    
    Args:
        genre_name (str): Name of the genre to search for
        
    Returns:
        List: List of books in the specified genre
    """
    global bookstore_onto
    
    if bookstore_onto is None:
        return []
    
    with bookstore_onto:
        genre = bookstore_onto.search_one(GenreName=genre_name)
        if genre:
            return list(bookstore_onto.search(HasGenre=genre))
    return []


def query_books_by_author(author_name: str) -> List:
    """
    Query books by author name.
    
    Args:
        author_name (str): Name of the author to search for
        
    Returns:
        List: List of books by the specified author
    """
    global bookstore_onto
    
    if bookstore_onto is None:
        return []
    
    with bookstore_onto:
        author = bookstore_onto.search_one(AuthorName=author_name)
        if author:
            return list(bookstore_onto.search(HasAuthor=author))
    return []


def query_low_stock_books(threshold: int = 10) -> List:
    """
    Query books with low stock (below threshold).
    
    Args:
        threshold (int): Stock level threshold
        
    Returns:
        List: List of books with stock below threshold
    """
    global bookstore_onto
    
    if bookstore_onto is None:
        return []
    
    low_stock = []
    with bookstore_onto:
        for book in bookstore_onto.Book.instances():
            if hasattr(book, 'AvailableQuantity') and book.AvailableQuantity <= threshold:
                low_stock.append(book)
    
    return low_stock


def get_customer_orders(customer_name: str) -> List:
    """
    Get all orders for a specific customer.
    
    Args:
        customer_name (str): Name of the customer
        
    Returns:
        List: List of orders placed by the customer
    """
    global bookstore_onto
    
    if bookstore_onto is None:
        return []
    
    with bookstore_onto:
        customer = bookstore_onto.search_one(CustomerName=customer_name)
        if customer and hasattr(customer, 'Purchases'):
            return list(customer.Purchases)
    return []


def print_ontology_stats():
    """
    Print statistics about the ontology.
    """
    global bookstore_onto
    
    if bookstore_onto is None:
        print("No ontology loaded.")
        return
    
    print("=" * 60)
    print("BOOKSTORE ONTOLOGY STATISTICS")
    print("=" * 60)
    print(f"Ontology IRI: {bookstore_onto.base_iri}")
    print(f"\nClasses: {len(list(bookstore_onto.classes()))}")
    print(f"Object Properties: {len(list(bookstore_onto.object_properties()))}")
    print(f"Data Properties: {len(list(bookstore_onto.data_properties()))}")
    print(f"\nInstances:")
    print(f"  Books: {len(list(bookstore_onto.Book.instances()))}")
    print(f"  Authors: {len(list(bookstore_onto.Author.instances()))}")
    print(f"  Customers: {len(list(bookstore_onto.Customer.instances()))}")
    print(f"  Employees: {len(list(bookstore_onto.Employee.instances()))}")
    print(f"  Orders: {len(list(bookstore_onto.Order.instances()))}")
    print("=" * 60)


if __name__ == "__main__":
    print("Creating Bookstore Ontology...")
    
    # Create ontology
    onto = create_ontology()
    print("✓ Ontology structure created")
    
    # Create sample data
    samples = create_sample_data()
    print("✓ Sample data added")
    
    # Print statistics
    print_ontology_stats()
    
    # Save ontology
    save_ontology(file_path="bookstore_ontology.owl")
    
    # Test queries
    print("\n" + "=" * 60)
    print("TESTING QUERIES")
    print("=" * 60)
    
    print("\n1. Books in Fiction genre:")
    fiction_books = query_books_by_genre("Fiction")
    for book in fiction_books:
        print(f"   - {book.BookTitle} ({book.ISBN})")
    
    print("\n2. Books by George Orwell:")
    orwell_books = query_books_by_author("George Orwell")
    for book in orwell_books:
        print(f"   - {book.BookTitle}")
    
    print("\n3. Low stock books (≤10):")
    low_stock = query_low_stock_books(10)
    for book in low_stock:
        print(f"   - {book.BookTitle}: {book.AvailableQuantity} units")
    
    print("\n4. Orders by Alice Johnson:")
    alice_orders = get_customer_orders("Alice Johnson")
    for order in alice_orders:
        print(f"   - Order {order.OrderID}: ${order.TotalAmount} ({order.OrderStatus})")
    
    print("\n✓ Phase 2 Complete: Ontology Definition Successful!")
