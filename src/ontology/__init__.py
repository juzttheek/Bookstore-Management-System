"""
Ontology package - handles ontology definitions and management for the bookstore system.

This package provides functionality to:
- Create and define OWL ontologies
- Define classes (Book, Customer, Employee, Order, etc.)
- Define properties (object and data properties)
- Save and load ontologies
- Query ontology data
"""

from .define_ontology import (
    create_ontology,
    load_ontology,
    save_ontology,
    get_ontology_instance,
    create_sample_data,
    query_books_by_genre,
    query_books_by_author,
    query_low_stock_books,
    get_customer_orders,
    print_ontology_stats,
)

__all__ = [
    'create_ontology',
    'load_ontology',
    'save_ontology',
    'get_ontology_instance',
    'create_sample_data',
    'query_books_by_genre',
    'query_books_by_author',
    'query_low_stock_books',
    'get_customer_orders',
    'print_ontology_stats',
]
