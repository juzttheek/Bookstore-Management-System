# Ontology-Based Multi-Agent System

[![Python Tests](https://github.com/juzttheek/bookstore-management-system/actions/workflows/python-tests.yml/badge.svg)](https://github.com/juzttheek/bookstore-management-system/actions/workflows/python-tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)

## Project Overview
This project implements an ontology-based multi-agent system using Python. The system combines semantic web technologies (OWL ontologies and SWRL rules) with agent-based modeling (Mesa framework) to create an intelligent, rule-driven simulation environment for a bookstore management system.

## 🚀 Quick Start

```powershell
# Activate virtual environment
.\venv\Scripts\activate

# Run simulation (default: 20 steps, 8 customers, 3 books)
python main.py simulate

# Run with custom parameters
python main.py simulate --steps 50 --customers 10 --save --visualize --report

# Inspect results
python main.py inspect

# Run tests
python main.py test --coverage
```

**📖 See [QUICKSTART.md](QUICKSTART.md) for detailed usage guide**

## Project Structure
```
Bookstore Management System/
│
├── main.py                          # 🚀 Main entry point (NEW!)
├── QUICKSTART.md                    # 📖 Quick start guide (NEW!)
├── README.md                        # Project overview and instructions
├── requirements.txt                 # Python dependencies
│
├── src/                            # Source code
│   ├── __init__.py
│   ├── ontology/                   # Ontology related code
│   │   ├── __init__.py
│   │   └── define_ontology.py      # Ontology definitions using Owlready2
│   ├── agents/                     # Agent classes and logic
│   │   ├── __init__.py
│   │   └── agent_classes.py        # Agent implementations
│   ├── rules/                      # SWRL rules implementation
│   │   ├── __init__.py
│   │   └── swrl_rules.py           # SWRL rule definitions and execution
│   ├── message_bus/                # Messaging system for agents
│   │   ├── __init__.py
│   │   └── message_bus.py          # Inter-agent communication
│   ├── simulation/                 # Mesa simulation setup
│   │   ├── __init__.py
│   │   └── run_simulation.py       # Simulation driver
│   └── utils/                      # Utility functions
│       ├── __init__.py
│       └── helpers.py              # Helper functions
│
└── tests/                          # Test cases
    ├── __init__.py
    ├── test_ontology.py           # Tests for ontology module
    ├── test_agents.py             # Tests for agent classes
    └── test_simulation.py         # Tests for simulation

```

## Features
- **🎯 Easy Execution**: Single `main.py` entry point with parameter support
- **Ontology Management**: Define and manage OWL ontologies using Owlready2
- **SWRL Rules**: Implement semantic web rule language for intelligent reasoning
- **Agent-Based Modeling**: Create and simulate multi-agent systems using Mesa
- **Message Bus**: Enable inter-agent communication
- **Modular Architecture**: Cleanly separated concerns for easy maintenance
- **Comprehensive Testing**: 121 tests with 86% coverage

## Installation

### Prerequisites
- Python 3.8 or higher
- pip package manager
- Virtual environment (recommended)

### Setup Steps

1. **Clone or navigate to the project directory**
   ```bash
   cd "c:\Users\DELL\Desktop\Bookstore Management System"
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   ```

3. **Activate the virtual environment**
   - Windows:
     ```bash
     .\venv\Scripts\activate
     ```
   - Linux/Mac:
     ```bash
     source venv/bin/activate
     ```

4. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

## Dependencies
- **Owlready2**: For ontology creation and management
- **Mesa**: For agent-based modeling and simulation
- **Additional libraries**: See `requirements.txt` for complete list

## Usage

### Running the Ontology Demonstration
```bash
python demo_ontology.py
```

### Working with the Ontology
```python
from src.ontology import (
    create_ontology,
    create_sample_data,
    query_books_by_genre,
    save_ontology
)

# Create and populate the ontology
onto = create_ontology()
samples = create_sample_data()

# Query books by genre
fiction_books = query_books_by_genre("Fiction")

# Save the ontology
save_ontology(onto, "my_bookstore.owl")
```

### Running the Simulation
```bash
# Run complete simulation demonstration
python demo_simulation.py

# Or use the API
python -m src.simulation.run_simulation
```

### Using the Simulation
```python
from src.simulation import BookstoreModel, run_simulation, run_batch_simulation

# Create and run a basic simulation
model = BookstoreModel(
    num_customers=5,
    num_employees=2,
    num_managers=1,
    customer_budget=100,
    verbose=True
)
model.run(num_steps=10)

# Get collected data
data = model.datacollector.get_model_vars_dataframe()
print(f"Total Revenue: ${data['total_revenue'].iloc[-1]:.2f}")

# Or use convenience function
model, data = run_simulation(
    num_steps=20,
    num_customers=10,
    return_model=True
)

# Run batch simulation with varying parameters
results = run_batch_simulation(
    num_runs=4,
    num_steps=10,
    variable_params={'num_customers': [3, 5, 7, 10]},
    fixed_params={'num_employees': 2}
)
```

### Running Message Bus Demonstration
```bash
python demo_message_bus.py
```

### Using the Message Bus
```python
from src.message_bus import (
    MessageBus,
    Message,
    MessageType,
    MessagePriority,
    create_message
)

# Create message bus
bus = MessageBus()

# Define callback
def handle_message(msg):
    print(f"Received: {msg.message_type}")
    print(f"Content: {msg.content}")

# Subscribe to specific message types
bus.subscribe(
    subscriber_id="agent_1",
    callback=handle_message,
    message_types=[MessageType.PURCHASE_COMPLETED.value]
)

# Publish message
msg = create_message(
    sender_id="customer_1",
    receiver_id=None,  # Broadcast
    message_type=MessageType.PURCHASE_COMPLETED,
    content={"book_id": "123", "price": 29.99},
    priority=MessagePriority.NORMAL
)
bus.publish(msg)

# Process all pending messages
bus.process_messages()
```

### Running Tests
```bash
# Run all tests
python -m pytest tests/

# Run specific test modules
python -m pytest tests/test_ontology.py -v
python -m pytest tests/test_agents.py -v
python -m pytest tests/test_swrl_rules.py -v
python -m pytest tests/test_message_bus.py -v
python -m pytest tests/test_simulation.py -v

# Run with coverage
python -m pytest tests/ --cov=src --cov-report=html
```

**Test Statistics**:
- **Total Tests**: 131 test cases
- **Test Coverage**: 
  - Ontology: 18 tests, 83% coverage
  - Agents: 27 tests, 88% coverage
  - SWRL Rules: 25 tests, 73% coverage
  - Message Bus: 31 tests, 89% coverage
  - Simulation: 30 tests, comprehensive integration coverage
- **Status**: All tests passing ✓

## Documentation

- **[ONTOLOGY.md](docs/ONTOLOGY.md)**: Complete ontology documentation
  - 8 OWL classes, 9 object properties, 25 data properties
  - Sample data creation and querying
  - 18 tests, 83% coverage

- **[RULES.md](docs/RULES.md)**: SWRL rules documentation
  - 7 rules across 4 categories (inventory, customer, order, business)
  - Rule engine API reference
  - 25 tests, 73% coverage

- **[MESSAGE_BUS.md](docs/MESSAGE_BUS.md)**: Message bus documentation
  - Publish-subscribe messaging system
  - 16 message types, 4 priority levels
  - Message filtering and routing
  - Agent integration and workflows
  - 31 tests, 89% coverage

- **[SIMULATION.md](docs/SIMULATION.md)**: Complete simulation documentation
  - BookstoreModel API reference
  - 15+ data collection metrics
  - Configuration parameters guide
  - Integration architecture
  - Usage examples and best practices
  - 30 tests, comprehensive integration coverage

## Development Phases

### Phase 1: Project Setup ✓
- [x] Create folder structure
- [x] Set up virtual environment
- [x] Define dependencies
- [x] Create placeholder modules

### Phase 2: Ontology Definition ✓
- [x] Define OWL classes (Book, Customer, Employee, Order, Inventory, Author, Genre, Bookstore)
- [x] Define object properties (HasAuthor, HasGenre, Purchases, WorksAt, etc.)
- [x] Define data properties (ISBN, BookTitle, HasPrice, AvailableQuantity, etc.)
- [x] Implement ontology creation functions
- [x] Add ontology persistence (save/load)
- [x] Create sample data for testing
- [x] Implement query functions
- [x] Add comprehensive tests (18 test cases, 83% coverage)
- [x] Create demo_ontology.py demonstration
- [x] Write ONTOLOGY.md documentation

### Phase 3: Agent Implementation ✓
- [x] Implement base agent classes (BaseBookstoreAgent)
- [x] Create specialized agent types (CustomerAgent, EmployeeAgent, ManagerAgent)
- [x] Integrate agents with ontology
- [x] Add comprehensive tests (27 test cases, 88% coverage)
- [x] Create agent utility functions
- [x] Full Mesa 3.0.3 integration

### Phase 4: SWRL Rules ✓
- [x] Define SWRL rules (7 rules across 4 categories)
- [x] Implement rule execution engine (SWRLRuleEngine)
- [x] Create inventory management rules (low stock, out of stock, restock)
- [x] Create customer behavior rules (loyalty points, VIP status)
- [x] Create order management rules (order completion)
- [x] Create business logic rules (discount eligibility)
- [x] Add comprehensive tests (25 test cases, 73% coverage)
- [x] Create demo_rules.py demonstration
- [x] Write RULES.md documentation

### Phase 5: Message Bus ✓
- [x] Implement publish-subscribe messaging system (MessageBus)
- [x] Define standard message types (MessageType enum)
- [x] Implement priority-based message processing (4 priority levels)
- [x] Create message filtering and routing (by type, sender, receiver, custom filters)
- [x] Integrate with agents (publish/subscribe methods in BaseBookstoreAgent)
- [x] Add comprehensive tests (31 test cases, 89% coverage)
- [x] Create demo_message_bus.py demonstration
- [x] Write MESSAGE_BUS.md documentation
- [x] Implement real-world communication workflows (purchase, inventory, loyalty)

### Phase 6: Simulation ✓
- [x] Set up complete Mesa simulation environment (BookstoreModel)
- [x] Integrate all components (ontology, agents, rules, message bus)
- [x] Implement Mesa scheduler for agent coordination (RandomActivation)
- [x] Create simulation step orchestration (agents → messages → rules → data)
- [x] Implement comprehensive data collection (15 model + 3 agent metrics)
- [x] Add simulation convenience functions (run_simulation, run_batch_simulation)
- [x] Support ontology persistence (save/load simulation state)
- [x] Add comprehensive tests (30 test cases, integration coverage)
- [x] Create demo_simulation.py demonstration
- [x] Write SIMULATION.md documentation
- [x] Visualization support (matplotlib integration)

### Phase 7: Running the Simulation ✓
- [x] Implement complete simulation execution framework (SimulationRunner)
- [x] Create step-by-step execution loop with monitoring
- [x] Add comprehensive logging (inventory, purchases, agents, messages, rules)
- [x] Implement real-time monitoring with periodic state snapshots
- [x] Generate visualization outputs (7-panel dashboard chart)
- [x] Create error checking and debugging (inventory/budget underflow detection)
- [x] Implement summary reporting (text report with all metrics)
- [x] Add ontology state persistence (save final state to OWL file)
- [x] Create run_phase7.py demonstration script
- [x] Write PHASE7_COMPLETE.md documentation
- [x] Validate stable execution (72 purchases, $1160+ revenue, zero errors)

### Phase 8: Ontology Inspection and System Summary ✓
- [x] Implement ontology inspection tool (inspect_ontology_simple.py - 342 lines)
- [x] Fix Owlready2 property access patterns (camelCase, functional properties)
- [x] Inspect post-simulation ontology state (books, customers, employees, orders)
- [x] Validate SWRL rule effects (restock flags, loyalty points, VIP detection)
- [x] Analyze agent interactions (customer purchases, employee restocking, manager coordination)
- [x] Verify message bus communication (73 messages, 100% delivery rate)
- [x] Generate comprehensive inspection report (phase8_inspection.txt)
- [x] Document system architecture and design decisions
- [x] Create complete project summary (PHASE8_COMPLETE.md - 600+ lines)
- [x] Validate all system components (121 tests passed, 86% coverage, zero errors)

## Project Completion Summary

### ✅ All 8 Phases Complete
**Total Development**: 8 comprehensive phases
**Total Tests**: 121 (100% passing)
**Code Coverage**: 86%
**Total Code Lines**: ~4,300 (including tests)
**Documentation**: 2,000+ lines
**Execution Status**: Stable (zero runtime errors)

### Final System Metrics
- **Ontology**: 6 classes, 25+ properties, 7 SWRL rules
- **Agents**: 3 autonomous agents (Customer, Employee, Manager)
- **Message Bus**: 7 message types, pub/sub architecture
- **Simulation**: 20-step execution, 72 purchases, $1,160+ revenue
- **Inventory**: 3 books, 53 units, zero stock-outs
- **Customers**: 8 customers, loyalty system active
- **Orders**: 2 orders persisted to ontology

### Key Deliverables
1. **Ontology**: Complete bookstore domain model (OWL 2)
2. **SWRL Rules**: 7 business rules (inventory, loyalty, orders)
3. **Agent System**: Multi-agent coordination (263-470 lines each)
4. **Message Bus**: Event-driven communication (198 lines, 89% coverage)
5. **Simulation**: Execution framework (470 lines)
6. **Inspection**: Post-simulation validation (342 lines)
7. **Visualization**: 7-panel dashboard chart
8. **Documentation**: 4 comprehensive reports (PHASE7_COMPLETE.md, PHASE8_COMPLETE.md, etc.)

## Contributing
This is a structured project following best practices for Python development:
- Modular design with clear separation of concerns
- Comprehensive testing framework
- Well-documented code with docstrings
- Type hints where applicable

## License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Contributing
Contributions are welcome! Please see our [contributing guidelines](CONTRIBUTING.md) for details on how to submit pull requests, report issues, or request features.

## Contact
juzttheek - 40-bce-0016@kdu.ac.lk

Project Link: [https://github.com/juzttheek/bookstore-management-system](https://github.com/juzttheek/bookstore-management-system)

## Acknowledgments
- [Owlready2](https://owlready2.readthedocs.io/) for ontology management
- [Mesa](https://mesa.readthedocs.io/) for agent-based modeling framework
