"""
Simulation Module

This module integrates all components (ontology, agents, SWRL rules, message bus)
into a complete multi-agent simulation using the Mesa framework.

The BookstoreModel class manages:
- Ontology creation and persistence
- Agent instantiation and scheduling
- SWRL rule application
- Message bus communication
- Data collection and metrics
- Simulation stepping and progression
"""

from mesa import Model
from mesa.time import RandomActivation
from mesa.datacollection import DataCollector
from typing import Dict, List, Any, Optional
import logging

from ..ontology import (
    create_ontology,
    create_sample_data,
    save_ontology,
    load_ontology
)
from ..agents import (
    CustomerAgent,
    EmployeeAgent,
    BookAgent,
    create_customer_agents,
    create_employee_agents,
    create_book_agents
)
from ..rules import SWRLRuleEngine, apply_all_rules
from ..message_bus import MessageBus, MessageType

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BookstoreModel(Model):
    """
    Complete bookstore multi-agent system model.
    
    Integrates ontology, agents, SWRL rules, and message bus for a fully
    functional bookstore simulation. Tracks inventory, customer purchases,
    employee actions, and applies business rules automatically.
    
    Attributes:
        ontology: OWL ontology instance
        message_bus: Message bus for agent communication
        rule_engine: SWRL rule engine for business logic
        schedule: Mesa scheduler for agent activation
        datacollector: Data collection for metrics
        verbose: Whether to print detailed logs
        current_step: Current simulation step number
    """
    
    def __init__(
        self,
        num_customers: int = 5,
        num_employees: int = 2,
        num_books: int = 20,
        initial_budget: float = 200.0,
        restock_threshold: int = 10,
        use_sample_data: bool = True,
        ontology_file: Optional[str] = None,
        apply_rules_every_step: bool = True,
        verbose: bool = True
    ):
        """
        Initialize the bookstore simulation model.
        
        Args:
            num_customers: Number of customer agents
            num_employees: Number of employee agents
            num_books: Number of book agents
            initial_budget: Starting budget for customers
            restock_threshold: Inventory level triggering restocking
            use_sample_data: Whether to create sample books in ontology
            ontology_file: Path to existing ontology file (None to create new)
            apply_rules_every_step: Whether to apply SWRL rules each step
            verbose: Whether to print detailed simulation logs
        """
        super().__init__()
        
        # Configuration
        self.num_customers = num_customers
        self.num_employees = num_employees
        self.num_books = num_books
        self.initial_budget = initial_budget
        self.restock_threshold = restock_threshold
        self.apply_rules_every_step = apply_rules_every_step
        self.verbose = verbose
        self.current_step = 0
        
        # Initialize scheduler
        self.schedule = RandomActivation(self)
        
        # Initialize ontology
        logger.info("Initializing ontology...")
        if ontology_file:
            self.ontology = load_ontology(ontology_file)
            logger.info(f"Loaded ontology from {ontology_file}")
        else:
            self.ontology = create_ontology()
            if use_sample_data:
                create_sample_data()
                logger.info("Created ontology with sample data")
            else:
                logger.info("Created empty ontology")
        
        # Initialize message bus
        logger.info("Initializing message bus...")
        self.message_bus = MessageBus(max_history=5000)
        
        # Initialize rule engine
        logger.info("Initializing SWRL rule engine...")
        self.rule_engine = SWRLRuleEngine(self.ontology)
        rules_result = self.rule_engine.initialize_all_rules()
        total_rules = rules_result.get('total_rules', rules_result.get('total', 0))
        logger.info(f"Initialized {total_rules} SWRL rules")
        
        # Create agents
        logger.info("Creating agents...")
        self._create_agents()
        
        # Initialize data collector
        logger.info("Setting up data collection...")
        self._setup_data_collector()
        
        # Collect initial data
        self.datacollector.collect(self)
        
        logger.info(f"BookstoreModel initialized with {self.schedule.get_agent_count()} agents")
        
    def _create_agents(self):
        """Create and register all agents with the scheduler."""
        # Create customer agents
        customers = create_customer_agents(
            model=self,
            count=self.num_customers,
            budget_range=(self.initial_budget * 0.8, self.initial_budget * 1.2)
        )
        for customer in customers:
            self.schedule.add(customer)
        logger.info(f"Created {len(customers)} customer agents")
        
        # Create employee agents
        employees = create_employee_agents(
            model=self,
            count=self.num_employees
        )
        # Set restock threshold on created employees
        for employee in employees:
            employee.restock_threshold = self.restock_threshold
            self.schedule.add(employee)
        logger.info(f"Created {len(employees)} employee agents")
        
        # Create book agents
        books = create_book_agents(
            model=self,
            count=self.num_books
        )
        for book in books:
            self.schedule.add(book)
        logger.info(f"Created {len(books)} book agents")
    
    def _setup_data_collector(self):
        """Set up data collection for simulation metrics."""
        # Model-level reporters
        model_reporters = {
            # Inventory metrics
            "total_books": self._get_total_books,
            "total_stock": self._get_total_stock,
            "low_stock_count": self._get_low_stock_count,
            "out_of_stock_count": self._get_out_of_stock_count,
            "avg_stock_per_book": self._get_avg_stock_per_book,
            
            # Purchase metrics
            "total_purchases": self._get_total_purchases,
            "total_revenue": self._get_total_revenue,
            
            # Agent metrics
            "active_customers": self._get_active_customers,
            "customers_shopping": self._get_customers_shopping,
            "employees_restocking": self._get_employees_restocking,
            
            # Message bus metrics
            "messages_published": lambda m: m.message_bus.statistics['published'],
            "messages_delivered": lambda m: m.message_bus.statistics['delivered'],
            "pending_messages": lambda m: len(m.message_bus.message_queue),
            
            # Rule application metrics
            "rules_applied": lambda m: getattr(m, 'last_rules_applied', 0),
            "rules_triggered": lambda m: getattr(m, 'last_rules_triggered', 0),
        }
        
        # Agent-level reporters
        agent_reporters = {
            "agent_type": lambda a: type(a).__name__,
            "active": lambda a: a.active,
            "actions_count": lambda a: len(a.actions_log),
        }
        
        self.datacollector = DataCollector(
            model_reporters=model_reporters,
            agent_reporters=agent_reporters
        )
    
    # Data collector helper methods
    
    def _get_total_books(self) -> int:
        """Get total number of book agents."""
        return len([agent for agent in self.schedule.agents if isinstance(agent, BookAgent)])
    
    def _get_total_stock(self) -> int:
        """Get total inventory stock across all book agents."""
        total = 0
        for agent in self.schedule.agents:
            if isinstance(agent, BookAgent):
                total += agent.stock
        return total
    
    def _get_low_stock_count(self) -> int:
        """Get count of books with low stock (below reorder point but not zero)."""
        count = 0
        for agent in self.schedule.agents:
            if isinstance(agent, BookAgent):
                if 0 < agent.stock <= agent.reorder_point:
                    count += 1
        return count
    
    def _get_out_of_stock_count(self) -> int:
        """Get count of books that are out of stock."""
        count = 0
        for agent in self.schedule.agents:
            if isinstance(agent, BookAgent):
                if agent.stock == 0:
                    count += 1
        return count
    
    def _get_avg_stock_per_book(self) -> float:
        """Get average stock level per book."""
        book_agents = [agent for agent in self.schedule.agents if isinstance(agent, BookAgent)]
        if not book_agents:
            return 0.0
        total_stock = sum(book.stock for book in book_agents)
        return total_stock / len(book_agents)
    
    def _get_total_purchases(self) -> int:
        """Get total number of purchases made."""
        total = 0
        for agent in self.schedule.agents:
            if isinstance(agent, BookAgent):
                total += agent.sales_count
        return total
    
    def _get_total_revenue(self) -> float:
        """Get total revenue from all sales."""
        total = 0.0
        for agent in self.schedule.agents:
            if isinstance(agent, BookAgent):
                total += agent.total_revenue
        return total
    
    def _get_active_customers(self) -> int:
        """Count active customers."""
        return sum(1 for a in self.schedule.agents 
                  if isinstance(a, CustomerAgent) and a.active)
    
    def _get_customers_shopping(self) -> int:
        """Count customers currently shopping (have budget)."""
        return sum(1 for a in self.schedule.agents 
                  if isinstance(a, CustomerAgent) and a.active and a.budget >= 5.0)
    
    def _get_employees_restocking(self) -> int:
        """Count employees who have restocked items."""
        return sum(1 for a in self.schedule.agents 
                  if isinstance(a, EmployeeAgent) and a.books_restocked > 0)
    
    def step(self):
        """
        Execute one step of the simulation.
        
        Step sequence:
        1. Activate all agents (they may publish messages)
        2. Process all messages through the message bus
        3. Apply SWRL rules to update ontology state
        4. Collect data for this step
        5. Increment step counter
        """
        self.current_step += 1
        
        if self.verbose:
            logger.info(f"\n{'='*60}")
            logger.info(f"Step {self.current_step}")
            logger.info(f"{'='*60}")
        
        # 1. Activate all agents
        if self.verbose:
            logger.info("Activating agents...")
        self.schedule.step()
        
        # 2. Process messages
        if self.verbose:
            logger.info("Processing messages...")
        messages_processed = self.message_bus.process_messages()
        if self.verbose and messages_processed > 0:
            logger.info(f"  Processed {messages_processed} messages")
        
        # 3. Apply SWRL rules
        if self.apply_rules_every_step:
            if self.verbose:
                logger.info("Applying SWRL rules...")
            rules_result = apply_all_rules(self.ontology)
            self.last_rules_applied = rules_result.get('rules_applied', 0)
            self.last_rules_triggered = rules_result.get('rules_triggered', 0)
            
            if self.verbose and self.last_rules_triggered > 0:
                logger.info(f"  {self.last_rules_triggered} rules triggered, "
                          f"{len(rules_result.get('modified_objects', []))} objects modified")
        
        # 4. Collect data
        self.datacollector.collect(self)
        
        if self.verbose:
            self._print_step_summary()
    
    def _print_step_summary(self):
        """Print summary of current step."""
        stats = self.message_bus.get_statistics()
        logger.info(f"\nStep {self.current_step} Summary:")
        logger.info(f"  Agents active: {self.schedule.get_agent_count()}")
        logger.info(f"  Total stock: {self._get_total_stock()}")
        logger.info(f"  Purchases: {self._get_total_purchases()}")
        logger.info(f"  Revenue: ${self._get_total_revenue():.2f}")
        logger.info(f"  Messages: {stats['published']} published, "
                   f"{stats['delivered']} delivered")
    
    def run(self, num_steps: int = 100):
        """
        Run the simulation for a specified number of steps.
        
        Args:
            num_steps: Number of simulation steps to execute
        """
        logger.info(f"\nStarting simulation for {num_steps} steps...")
        logger.info(f"Configuration:")
        logger.info(f"  Customers: {self.num_customers}")
        logger.info(f"  Employees: {self.num_employees}")
        logger.info(f"  Managers: {self.num_managers}")
        logger.info(f"  Initial books: {len(list(self.ontology.Book.instances()))}")
        logger.info(f"  Initial stock: {self._get_total_stock()}")
        
        for i in range(num_steps):
            self.step()
        
        logger.info(f"\n{'='*60}")
        logger.info("Simulation completed!")
        logger.info(f"{'='*60}")
        self._print_final_summary()
    
    def _print_final_summary(self):
        """Print final simulation summary."""
        logger.info("\nFinal Statistics:")
        logger.info(f"  Total steps: {self.current_step}")
        logger.info(f"  Total purchases: {self._get_total_purchases()}")
        logger.info(f"  Total revenue: ${self._get_total_revenue():.2f}")
        logger.info(f"  Final stock: {self._get_total_stock()}")
        logger.info(f"  Low stock items: {self._get_low_stock_count()}")
        logger.info(f"  Out of stock items: {self._get_out_of_stock_count()}")
        
        stats = self.message_bus.get_statistics()
        logger.info(f"\nMessage Bus Statistics:")
        logger.info(f"  Total published: {stats['published']}")
        logger.info(f"  Total delivered: {stats['delivered']}")
        logger.info(f"  By type: {stats['by_type']}")
        
        # Agent statistics
        customer_purchases = []
        employee_restocks = []
        
        for agent in self.schedule.agents:
            if isinstance(agent, CustomerAgent):
                customer_purchases.append(len(agent.purchased_books))
            elif isinstance(agent, EmployeeAgent):
                employee_restocks.append(agent.books_restocked)
        
        if customer_purchases:
            logger.info(f"\nCustomer Activity:")
            logger.info(f"  Avg purchases: {sum(customer_purchases) / len(customer_purchases):.1f}")
            logger.info(f"  Max purchases: {max(customer_purchases)}")
        
        if employee_restocks:
            logger.info(f"\nEmployee Activity:")
            logger.info(f"  Avg restocks: {sum(employee_restocks) / len(employee_restocks):.1f}")
            logger.info(f"  Total restocks: {sum(employee_restocks)}")
    
    def get_dataframe(self):
        """
        Get collected data as a pandas DataFrame.
        
        Returns:
            DataFrame with model and agent data
        """
        return self.datacollector.get_model_vars_dataframe()
    
    def get_ontology(self):
        """
        Get the ontology instance.
        
        Returns:
            Ontology instance
        """
        return self.ontology
    
    def save_ontology(self, filename: str = "bookstore_simulation.owl"):
        """
        Save the current ontology state to a file.
        
        Args:
            filename: Output filename
        """
        save_ontology(self.ontology, filename)
        logger.info(f"Ontology saved to {filename}")


# Legacy class for backwards compatibility
class MultiAgentModel(BookstoreModel):
    """Legacy model class - redirects to BookstoreModel."""
    def __init__(self, num_agents=10):
        super().__init__(
            num_customers=max(1, num_agents // 2),
            num_employees=max(1, num_agents // 4),
            num_managers=1
        )


def run_simulation(
    num_steps: int = 100,
    num_customers: int = 5,
    num_employees: int = 2,
    num_managers: int = 1,
    initial_budget: float = 200.0,
    restock_threshold: int = 10,
    verbose: bool = True,
    return_model: bool = False
):
    """
    Run a bookstore simulation with specified parameters.
    
    Args:
        num_steps: Number of simulation steps to run
        num_customers: Number of customer agents
        num_employees: Number of employee agents  
        num_managers: Number of manager agents
        initial_budget: Starting budget for customers
        restock_threshold: Inventory level triggering restocking
        verbose: Whether to print detailed logs
        return_model: If True, return the model; otherwise just run
        
    Returns:
        BookstoreModel if return_model=True, otherwise None
    """
    # Create and configure model
    model = BookstoreModel(
        num_customers=num_customers,
        num_employees=num_employees,
        num_managers=num_managers,
        initial_budget=initial_budget,
        restock_threshold=restock_threshold,
        use_sample_data=True,
        ontology_file=None,
        apply_rules_every_step=True,
        verbose=verbose
    )
    
    # Run simulation
    model.run(num_steps)
    
    # Return model if requested
    if return_model:
        return model
    else:
        return None


def run_batch_simulation(
    num_runs: int = 10,
    num_steps: int = 100,
    variable_params: Optional[Dict[str, List]] = None,
    fixed_params: Optional[Dict[str, Any]] = None
):
    """
    Run multiple simulations with different parameters.
    
    Args:
        num_runs: Number of simulation runs
        num_steps: Steps per run
        variable_params: Parameters to vary (dict of param_name: [values])
        fixed_params: Parameters to keep constant
        
    Returns:
        List of completed models
    """
    variable_params = variable_params or {}
    fixed_params = fixed_params or {}
    
    results = []
    
    for run in range(num_runs):
        logger.info(f"\n{'='*60}")
        logger.info(f"Batch Run {run + 1}/{num_runs}")
        logger.info(f"{'='*60}")
        
        # Combine parameters
        params = fixed_params.copy()
        
        # Add variable parameters (cycle through values)
        for param_name, param_values in variable_params.items():
            params[param_name] = param_values[run % len(param_values)]
        
        # Run simulation
        model = BookstoreModel(**params)
        model.run(num_steps)
        results.append(model)
    
    logger.info(f"\nCompleted {num_runs} batch simulations")
    return results


if __name__ == "__main__":
    print("="*70)
    print(" " * 20 + "BOOKSTORE SIMULATION")
    print("="*70)
    print("\nRunning demo simulation...")
    print("Configuration:")
    print("  - 5 customers with $200 budget each")
    print("  - 2 employees")
    print("  - 1 manager")
    print("  - 50 simulation steps")
    print("  - SWRL rules enabled")
    print("  - Message bus enabled")
    print()
    
    # Run simulation
    model = run_simulation(
        num_steps=50,
        num_customers=5,
        num_employees=2,
        num_managers=1,
        initial_budget=200.0,
        restock_threshold=10,
        verbose=True,
        return_model=True
    )
    
    # Show final data
    if model:
        print("\n" + "="*70)
        print("Simulation data available in model.get_dataframe()")
        print("To save ontology: model.save_ontology('output.owl')")
        print("="*70)
