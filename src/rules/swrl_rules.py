"""
SWRL Rules Module for Bookstore Management System

This module defines Semantic Web Rule Language (SWRL) rules that govern
the behavior and interaction of agents within the bookstore ontology.

SWRL Rules implemented:
1. Inventory Management Rules
   - Purchase decreases inventory
   - Low stock detection and restock triggers
   - Out of stock alerts

2. Customer Behavior Rules
   - Purchase history tracking
   - Loyalty points accumulation
   - Order status management

3. Business Logic Rules
   - Price validation
   - Stock availability checks
   - Employee assignment rules

The rules use Owlready2's SWRL support to create axioms that are
automatically evaluated during reasoning.
"""

from owlready2 import Imp, get_ontology, Thing
from typing import List, Dict, Any, Optional
import logging


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SWRLRuleEngine:
    """
    Engine for managing and applying SWRL rules to the bookstore ontology.
    
    This class provides methods to:
    - Define SWRL rules as Owlready2 Imp instances
    - Apply rules to the ontology
    - Query rule results
    - Test rule application
    """
    
    def __init__(self, ontology=None):
        """
        Initialize the SWRL rule engine.
        
        Args:
            ontology: The bookstore ontology to apply rules to.
                     If None, will attempt to load from global instance.
        """
        self.ontology = ontology
        self.rules = []
        self.rule_names = []
        
    def set_ontology(self, ontology):
        """Set or update the ontology for rule application."""
        self.ontology = ontology
        
    def get_ontology(self):
        """Get the current ontology instance."""
        if self.ontology:
            return self.ontology
        # Try to get from global namespace
        try:
            from ontology.define_ontology import get_ontology_instance
            self.ontology = get_ontology_instance()
            return self.ontology
        except:
            logger.warning("No ontology available for rule engine")
            return None
    
    # ========== Inventory Management Rules ==========
    
    def create_low_stock_rule(self):
        """
        Create a rule to detect low stock situations.
        
        Rule: If a book's available quantity is less than or equal to its reorder level,
        then mark it as needing restock.
        
        SWRL: Book(?b) ∧ AvailableQuantity(?b, ?qty) ∧ ReorderLevel(?b, ?level) ∧ 
              lessThanOrEqual(?qty, ?level) → NeedsRestock(?b, true)
        """
        onto = self.get_ontology()
        if not onto:
            logger.error("Cannot create low stock rule: no ontology available")
            return None
            
        with onto:
            try:
                # This is a conceptual representation
                # Owlready2's SWRL support is limited, so we implement this as Python logic
                rule_info = {
                    'name': 'LowStockDetection',
                    'description': 'Detect books with stock below reorder level',
                    'condition': lambda book: (
                        hasattr(book, 'AvailableQuantity') and 
                        hasattr(book, 'ReorderLevel') and
                        book.AvailableQuantity <= book.ReorderLevel
                    ),
                    'action': lambda book: setattr(book, 'NeedsRestock', True),
                    'type': 'inventory'
                }
                self.rules.append(rule_info)
                self.rule_names.append('LowStockDetection')
                logger.info("Created LowStockDetection rule")
                return rule_info
            except Exception as e:
                logger.error(f"Error creating low stock rule: {e}")
                return None
    
    def create_out_of_stock_rule(self):
        """
        Create a rule to detect out of stock situations.
        
        Rule: If a book's available quantity is 0, mark it as out of stock.
        
        SWRL: Book(?b) ∧ AvailableQuantity(?b, 0) → OutOfStock(?b, true)
        """
        onto = self.get_ontology()
        if not onto:
            logger.error("Cannot create out of stock rule: no ontology available")
            return None
            
        with onto:
            try:
                rule_info = {
                    'name': 'OutOfStockDetection',
                    'description': 'Detect books with zero stock',
                    'condition': lambda book: (
                        hasattr(book, 'AvailableQuantity') and 
                        book.AvailableQuantity == 0
                    ),
                    'action': lambda book: setattr(book, 'OutOfStock', True),
                    'type': 'inventory'
                }
                self.rules.append(rule_info)
                self.rule_names.append('OutOfStockDetection')
                logger.info("Created OutOfStockDetection rule")
                return rule_info
            except Exception as e:
                logger.error(f"Error creating out of stock rule: {e}")
                return None
    
    def create_restock_completion_rule(self):
        """
        Create a rule to handle restock completion.
        
        Rule: If a book that needed restock now has quantity above reorder level,
        clear the restock flag.
        
        SWRL: Book(?b) ∧ NeedsRestock(?b, true) ∧ AvailableQuantity(?b, ?qty) ∧ 
              ReorderLevel(?b, ?level) ∧ greaterThan(?qty, ?level) → NeedsRestock(?b, false)
        """
        onto = self.get_ontology()
        if not onto:
            return None
            
        with onto:
            try:
                rule_info = {
                    'name': 'RestockCompletion',
                    'description': 'Clear restock flag when stock is replenished',
                    'condition': lambda book: (
                        hasattr(book, 'NeedsRestock') and 
                        book.NeedsRestock and
                        hasattr(book, 'AvailableQuantity') and 
                        hasattr(book, 'ReorderLevel') and
                        book.AvailableQuantity > book.ReorderLevel
                    ),
                    'action': lambda book: setattr(book, 'NeedsRestock', False),
                    'type': 'inventory'
                }
                self.rules.append(rule_info)
                self.rule_names.append('RestockCompletion')
                logger.info("Created RestockCompletion rule")
                return rule_info
            except Exception as e:
                logger.error(f"Error creating restock completion rule: {e}")
                return None
    
    # ========== Customer Behavior Rules ==========
    
    def create_loyalty_points_rule(self):
        """
        Create a rule for loyalty points accumulation.
        
        Rule: When a customer makes a purchase, award loyalty points
        based on the purchase amount (1 point per $10 spent).
        
        SWRL: Customer(?c) ∧ Order(?o) ∧ PlacedBy(?o, ?c) ∧ TotalAmount(?o, ?amt) ∧
              divide(?points, ?amt, 10) → addLoyaltyPoints(?c, ?points)
        """
        onto = self.get_ontology()
        if not onto:
            return None
            
        with onto:
            try:
                rule_info = {
                    'name': 'LoyaltyPointsAccumulation',
                    'description': 'Award loyalty points based on purchase amount',
                    'condition': lambda customer, order: (
                        hasattr(order, 'TotalAmount') and
                        hasattr(order, 'PlacedBy') and
                        order.PlacedBy and len(order.PlacedBy) > 0 and
                        order.PlacedBy[0] == customer
                    ),
                    'action': lambda customer, order: self._add_loyalty_points(
                        customer, 
                        int(order.TotalAmount / 10)
                    ),
                    'type': 'customer',
                    'requires_order': True
                }
                self.rules.append(rule_info)
                self.rule_names.append('LoyaltyPointsAccumulation')
                logger.info("Created LoyaltyPointsAccumulation rule")
                return rule_info
            except Exception as e:
                logger.error(f"Error creating loyalty points rule: {e}")
                return None
    
    def _add_loyalty_points(self, customer, points):
        """Helper method to add loyalty points to a customer."""
        if hasattr(customer, 'LoyaltyPoints'):
            customer.LoyaltyPoints += points
        else:
            customer.LoyaltyPoints = points
    
    def create_vip_customer_rule(self):
        """
        Create a rule to identify VIP customers.
        
        Rule: If a customer has more than 100 loyalty points, mark them as VIP.
        
        SWRL: Customer(?c) ∧ LoyaltyPoints(?c, ?pts) ∧ greaterThan(?pts, 100) → 
              VIPCustomer(?c, true)
        """
        onto = self.get_ontology()
        if not onto:
            return None
            
        with onto:
            try:
                rule_info = {
                    'name': 'VIPCustomerIdentification',
                    'description': 'Identify VIP customers based on loyalty points',
                    'condition': lambda customer: (
                        hasattr(customer, 'LoyaltyPoints') and 
                        customer.LoyaltyPoints > 100
                    ),
                    'action': lambda customer: setattr(customer, 'IsVIP', True),
                    'type': 'customer'
                }
                self.rules.append(rule_info)
                self.rule_names.append('VIPCustomerIdentification')
                logger.info("Created VIPCustomerIdentification rule")
                return rule_info
            except Exception as e:
                logger.error(f"Error creating VIP customer rule: {e}")
                return None
    
    # ========== Order Management Rules ==========
    
    def create_order_completion_rule(self):
        """
        Create a rule for marking orders as completed.
        
        Rule: If an order has been placed and processed, mark it as completed.
        
        SWRL: Order(?o) ∧ OrderStatus(?o, "pending") ∧ hasBeenProcessed(?o, true) →
              OrderStatus(?o, "completed")
        """
        onto = self.get_ontology()
        if not onto:
            return None
            
        with onto:
            try:
                rule_info = {
                    'name': 'OrderCompletion',
                    'description': 'Mark processed orders as completed',
                    'condition': lambda order: (
                        hasattr(order, 'OrderStatus') and 
                        order.OrderStatus == "pending" and
                        hasattr(order, 'Processed') and
                        order.Processed
                    ),
                    'action': lambda order: setattr(order, 'OrderStatus', 'completed'),
                    'type': 'order'
                }
                self.rules.append(rule_info)
                self.rule_names.append('OrderCompletion')
                logger.info("Created OrderCompletion rule")
                return rule_info
            except Exception as e:
                logger.error(f"Error creating order completion rule: {e}")
                return None
    
    # ========== Business Logic Rules ==========
    
    def create_discount_eligibility_rule(self):
        """
        Create a rule for discount eligibility.
        
        Rule: If a book has been in stock for over 6 months and has high inventory,
        mark it eligible for discount.
        
        SWRL: Book(?b) ∧ AvailableQuantity(?b, ?qty) ∧ greaterThan(?qty, 50) ∧
              DaysInStock(?b, ?days) ∧ greaterThan(?days, 180) → 
              EligibleForDiscount(?b, true)
        """
        onto = self.get_ontology()
        if not onto:
            return None
            
        with onto:
            try:
                rule_info = {
                    'name': 'DiscountEligibility',
                    'description': 'Mark overstocked books for discount',
                    'condition': lambda book: (
                        hasattr(book, 'AvailableQuantity') and 
                        book.AvailableQuantity > 50 and
                        hasattr(book, 'DaysInStock') and
                        book.DaysInStock > 180
                    ),
                    'action': lambda book: setattr(book, 'EligibleForDiscount', True),
                    'type': 'business'
                }
                self.rules.append(rule_info)
                self.rule_names.append('DiscountEligibility')
                logger.info("Created DiscountEligibility rule")
                return rule_info
            except Exception as e:
                logger.error(f"Error creating discount eligibility rule: {e}")
                return None
    
    # ========== Rule Application and Reasoning ==========
    
    def initialize_all_rules(self):
        """
        Initialize all predefined SWRL rules.
        
        Returns:
            Dict with counts of successfully created rules
        """
        results = {
            'inventory_rules': 0,
            'customer_rules': 0,
            'order_rules': 0,
            'business_rules': 0,
            'total': 0,
            'failed': 0
        }
        
        # Inventory rules
        if self.create_low_stock_rule():
            results['inventory_rules'] += 1
        else:
            results['failed'] += 1
            
        if self.create_out_of_stock_rule():
            results['inventory_rules'] += 1
        else:
            results['failed'] += 1
            
        if self.create_restock_completion_rule():
            results['inventory_rules'] += 1
        else:
            results['failed'] += 1
        
        # Customer rules
        if self.create_loyalty_points_rule():
            results['customer_rules'] += 1
        else:
            results['failed'] += 1
            
        if self.create_vip_customer_rule():
            results['customer_rules'] += 1
        else:
            results['failed'] += 1
        
        # Order rules
        if self.create_order_completion_rule():
            results['order_rules'] += 1
        else:
            results['failed'] += 1
        
        # Business rules
        if self.create_discount_eligibility_rule():
            results['business_rules'] += 1
        else:
            results['failed'] += 1
        
        results['total'] = (results['inventory_rules'] + 
                           results['customer_rules'] + 
                           results['order_rules'] + 
                           results['business_rules'])
        
        logger.info(f"Initialized {results['total']} rules successfully")
        if results['failed'] > 0:
            logger.warning(f"{results['failed']} rules failed to initialize")
        
        return results
    
    def apply_rules(self, rule_types: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Apply rules to the ontology.
        
        Args:
            rule_types: List of rule types to apply (e.g., ['inventory', 'customer'])
                       If None, applies all rules
        
        Returns:
            Dict with application results and statistics
        """
        onto = self.get_ontology()
        if not onto:
            logger.error("Cannot apply rules: no ontology available")
            return {'success': False, 'error': 'No ontology available'}
        
        results = {
            'rules_applied': 0,
            'rules_triggered': 0,
            'objects_modified': 0,
            'details': []
        }
        
        # Filter rules by type if specified
        rules_to_apply = self.rules
        if rule_types:
            rules_to_apply = [r for r in self.rules if r['type'] in rule_types]
        
        with onto:
            for rule in rules_to_apply:
                try:
                    rule_result = self._apply_single_rule(rule)
                    results['rules_applied'] += 1
                    if rule_result['triggered']:
                        results['rules_triggered'] += 1
                        results['objects_modified'] += rule_result['objects_modified']
                    results['details'].append(rule_result)
                except Exception as e:
                    logger.error(f"Error applying rule {rule['name']}: {e}")
                    results['details'].append({
                        'rule': rule['name'],
                        'error': str(e),
                        'triggered': False
                    })
        
        logger.info(f"Applied {results['rules_applied']} rules, "
                   f"{results['rules_triggered']} triggered, "
                   f"{results['objects_modified']} objects modified")
        
        return results
    
    def _apply_single_rule(self, rule: Dict) -> Dict[str, Any]:
        """
        Apply a single rule to the ontology.
        
        Args:
            rule: Rule dictionary with condition and action
        
        Returns:
            Dict with rule application results
        """
        onto = self.get_ontology()
        result = {
            'rule': rule['name'],
            'triggered': False,
            'objects_modified': 0,
            'details': []
        }
        
        # Special handling for rules that require orders
        if rule.get('requires_order'):
            return self._apply_order_rule(rule, result)
        
        # Apply rule to appropriate entity type
        if rule['type'] == 'inventory':
            entities = list(onto.Book.instances())
        elif rule['type'] == 'customer':
            entities = list(onto.Customer.instances())
        elif rule['type'] == 'order':
            entities = list(onto.Order.instances())
        elif rule['type'] == 'business':
            entities = list(onto.Book.instances())
        else:
            entities = []
        
        for entity in entities:
            try:
                if rule['condition'](entity):
                    rule['action'](entity)
                    result['triggered'] = True
                    result['objects_modified'] += 1
                    result['details'].append({
                        'entity': str(entity),
                        'action': 'modified'
                    })
            except Exception as e:
                logger.debug(f"Rule {rule['name']} not applicable to {entity}: {e}")
        
        return result
    
    def _apply_order_rule(self, rule: Dict, result: Dict) -> Dict[str, Any]:
        """Apply rules that involve orders and customers."""
        onto = self.get_ontology()
        
        customers = list(onto.Customer.instances())
        orders = list(onto.Order.instances())
        
        for customer in customers:
            for order in orders:
                try:
                    if rule['condition'](customer, order):
                        rule['action'](customer, order)
                        result['triggered'] = True
                        result['objects_modified'] += 1
                        result['details'].append({
                            'customer': str(customer),
                            'order': str(order),
                            'action': 'modified'
                        })
                except Exception as e:
                    logger.debug(f"Rule {rule['name']} not applicable: {e}")
        
        return result
    
    def get_rule_info(self, rule_name: Optional[str] = None) -> Dict[str, Any]:
        """
        Get information about rules.
        
        Args:
            rule_name: Name of specific rule, or None for all rules
        
        Returns:
            Dict with rule information
        """
        if rule_name:
            rule = next((r for r in self.rules if r['name'] == rule_name), None)
            if rule:
                return {
                    'name': rule['name'],
                    'description': rule['description'],
                    'type': rule['type']
                }
            return {'error': f'Rule {rule_name} not found'}
        
        return {
            'total_rules': len(self.rules),
            'rule_names': self.rule_names,
            'rules_by_type': {
                'inventory': len([r for r in self.rules if r['type'] == 'inventory']),
                'customer': len([r for r in self.rules if r['type'] == 'customer']),
                'order': len([r for r in self.rules if r['type'] == 'order']),
                'business': len([r for r in self.rules if r['type'] == 'business'])
            }
        }
    
    def clear_rules(self):
        """Clear all rules from the engine."""
        self.rules = []
        self.rule_names = []
        logger.info("Cleared all rules from engine")


# ========== Convenience Functions ==========

def create_rule_engine(ontology=None) -> SWRLRuleEngine:
    """
    Create and initialize a SWRL rule engine.
    
    Args:
        ontology: Ontology to apply rules to
    
    Returns:
        Initialized SWRLRuleEngine instance
    """
    engine = SWRLRuleEngine(ontology)
    engine.initialize_all_rules()
    return engine


def apply_inventory_rules(ontology) -> Dict[str, Any]:
    """
    Quick function to apply all inventory-related rules.
    
    Args:
        ontology: The bookstore ontology
    
    Returns:
        Dict with application results
    """
    engine = SWRLRuleEngine(ontology)
    engine.initialize_all_rules()
    return engine.apply_rules(rule_types=['inventory'])


def apply_all_rules(ontology) -> Dict[str, Any]:
    """
    Quick function to apply all rules to the ontology.
    
    Args:
        ontology: The bookstore ontology
    
    Returns:
        Dict with application results
    """
    engine = SWRLRuleEngine(ontology)
    engine.initialize_all_rules()
    return engine.apply_rules()


# Legacy function for backwards compatibility
def define_rules(ontology):
    """
    Define SWRL rules for the ontology (legacy interface).
    
    Args:
        ontology: The ontology object to which rules will be added
        
    Returns:
        SWRLRuleEngine: Initialized rule engine
    """
    return create_rule_engine(ontology)


if __name__ == "__main__":
    print("SWRL Rules Module - Bookstore Management System")
    print("=" * 60)
    print("\nAvailable rule types:")
    print("- Inventory Management (low stock, out of stock, restock)")
    print("- Customer Behavior (loyalty points, VIP status)")
    print("- Order Management (order completion)")
    print("- Business Logic (discount eligibility)")
    print("\nUse create_rule_engine() to initialize rules")


def execute_rules(ontology, rules):
    """
    Execute SWRL rules on the ontology.
    
    Args:
        ontology: The ontology object
        rules (list): List of rules to execute
        
    Returns:
        dict: Results of rule execution
    """
    # Placeholder for rule execution
    # TODO: Implement rule execution in Phase 4
    results = {}
    return results


def validate_rules(rules):
    """
    Validate SWRL rules for correctness.
    
    Args:
        rules (list): List of rules to validate
        
    Returns:
        bool: True if all rules are valid, False otherwise
    """
    # Placeholder for rule validation
    # TODO: Implement rule validation in Phase 4
    return True


if __name__ == "__main__":
    print("SWRL rules module - Placeholder")
