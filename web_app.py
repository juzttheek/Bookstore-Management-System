"""
Flask Web Application for Bookstore Management System
Modern dark-themed web interface
"""

from flask import Flask, render_template, jsonify, request, send_file, Response
from src.simulation.run_simulation import BookstoreModel
import os
import json
import io
import csv
from datetime import datetime
import webbrowser
import threading
import types
from owlready2 import destroy_entity

app = Flask(__name__, 
            template_folder='web/templates',
            static_folder='web/static')

# Global simulation state
simulation = None
simulation_config = {
    'steps': 100,
    'num_customers': 10,
    'num_employees': 3,
    'num_books': 20,
    'initial_budget': 200
}
current_step = 0
is_running = False

@app.route('/')
def index():
    """Dashboard page"""
    return render_template('dashboard.html')

@app.route('/agents')
def agents():
    """Agents management page"""
    return render_template('agents.html')

@app.route('/inventory')
def inventory():
    """Inventory management page"""
    return render_template('inventory.html')

@app.route('/simulation')
def simulation_control():
    """Simulation control page"""
    return render_template('simulation.html')

@app.route('/reports')
def reports():
    """Reports and analytics page"""
    return render_template('reports.html')

@app.route('/ontology')
def ontology():
    """Ontology viewer page"""
    return render_template('ontology.html')

# ==================== API ENDPOINTS ====================

@app.route('/api/simulation/start', methods=['POST'])
def start_simulation():
    """Start a new simulation"""
    global simulation, is_running, current_step, simulation_config
    
    try:
        data = request.get_json() or {}
        
        # Update config with provided values
        simulation_config.update({
            'steps': data.get('steps', 100),
            'num_customers': data.get('num_customers', 10),
            'num_employees': data.get('num_employees', 3),
            'num_books': data.get('num_books', 20),
            'initial_budget': data.get('initial_budget', 200)
        })
        
        # Create new model instance with BookAgents
        simulation = BookstoreModel(
            num_customers=simulation_config['num_customers'],
            num_employees=simulation_config['num_employees'],
            num_books=simulation_config['num_books'],
            initial_budget=simulation_config['initial_budget'],
            use_sample_data=True,
            verbose=False
        )
        
        current_step = 0
        is_running = True
        
        # Run simulation steps
        for i in range(simulation_config['steps']):
            simulation.step()
            current_step = i + 1
        
        is_running = False
        
        return jsonify({
            'success': True,
            'message': 'Simulation completed',
            'steps': current_step,
            'config': simulation_config
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/simulation/status', methods=['GET'])
def get_simulation_status():
    """Get current simulation status"""
    global simulation, is_running, current_step, simulation_config
    
    return jsonify({
        'running': is_running,
        'current_step': current_step,
        'total_steps': simulation_config['steps'],
        'has_simulation': simulation is not None,
        'config': simulation_config
    })

@app.route('/api/inventory/restock', methods=['POST'])
def restock_book():
    """Manually restock a book"""
    global simulation
    
    if simulation is None:
        return jsonify({
            'success': False,
            'error': 'No simulation running'
        }), 400
    
    try:
        data = request.get_json()
        isbn = data.get('isbn')
        quantity = int(data.get('quantity', 10))
        
        if not isbn:
            return jsonify({
                'success': False,
                'error': 'ISBN required'
            }), 400
        
        if quantity <= 0:
            return jsonify({
                'success': False,
                'error': 'Quantity must be positive'
            }), 400
        
        # Find the book agent
        from src.agents import BookAgent, EmployeeAgent
        
        book_agent = None
        for agent in simulation.schedule.agents:
            if isinstance(agent, BookAgent) and agent.isbn == isbn:
                book_agent = agent
                break
        
        if not book_agent:
            return jsonify({
                'success': False,
                'error': f'Book with ISBN {isbn} not found'
            }), 404
        
        # Find an employee to perform the restock
        employee = None
        for agent in simulation.schedule.agents:
            if isinstance(agent, EmployeeAgent):
                employee = agent
                break
        
        if not employee:
            # Fallback: directly restock the book
            old_stock = book_agent.stock
            book_agent.restock(quantity)
            
            return jsonify({
                'success': True,
                'message': f'Restocked {book_agent.title}',
                'book': {
                    'isbn': book_agent.isbn,
                    'title': book_agent.title,
                    'old_stock': old_stock,
                    'new_stock': book_agent.stock,
                    'quantity_added': quantity
                }
            })
        
        # Use employee to restock
        success = employee.restock_book(book_agent, quantity)
        
        if success:
            return jsonify({
                'success': True,
                'message': f'{employee.name} restocked {book_agent.title}',
                'book': {
                    'isbn': book_agent.isbn,
                    'title': book_agent.title,
                    'stock': book_agent.stock,
                    'quantity_added': quantity
                },
                'employee': {
                    'id': employee.unique_id,
                    'name': employee.name,
                    'total_restocked': employee.books_restocked
                }
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Restock operation failed'
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/metrics', methods=['GET'])
def get_metrics():
    """Get simulation metrics from datacollector"""
    global simulation
    
    if simulation is None:
        return jsonify({
            'total_books': 0,
            'total_revenue': 0,
            'total_purchases': 0,
            'active_customers': 0,
            'current_stock': 0,
            'low_stock_alerts': 0,
            'out_of_stock': 0,
            'customers_shopping': 0,
            'employees_restocking': 0,
            'rules_applied': 0,
            'rules_triggered': 0,
            'messages_sent': 0,
            'messages_delivered': 0,
            'avg_stock_per_book': 0
        })
    
    try:
        from src.agents import BookAgent, CustomerAgent, EmployeeAgent
        
        # Try to get data from datacollector first (if simulation has run)
        if hasattr(simulation, 'datacollector') and simulation.datacollector:
            try:
                model_data = simulation.datacollector.get_model_vars_dataframe()
                
                if len(model_data) > 0:
                    # Get the last row (most recent step)
                    latest = model_data.iloc[-1]
                    
                    return jsonify({
                        'total_books': int(latest.get('total_books', 0)),
                        'total_revenue': round(float(latest.get('total_revenue', 0)), 2),
                        'total_purchases': int(latest.get('total_purchases', 0)),
                        'active_customers': int(latest.get('active_customers', 0)),
                        'current_stock': int(latest.get('total_stock', 0)),
                        'low_stock_alerts': int(latest.get('low_stock_count', 0)),
                        'out_of_stock': int(latest.get('out_of_stock_count', 0)),
                        'customers_shopping': int(latest.get('customers_shopping', 0)),
                        'employees_restocking': int(latest.get('employees_restocking', 0)),
                        'rules_applied': int(latest.get('rules_applied', 0)),
                        'rules_triggered': int(latest.get('rules_triggered', 0)),
                        'messages_sent': int(latest.get('messages_published', 0)),
                        'messages_delivered': int(latest.get('messages_delivered', 0)),
                        'avg_stock_per_book': round(float(latest.get('avg_stock_per_book', 0)), 2)
                    })
            except Exception as e:
                print(f"Error reading from datacollector: {e}")
                # Fall through to calculate from agents
        
        # Fallback: Calculate from current agent state (for real-time during simulation)
        total_books = 0
        total_stock = 0
        low_stock = 0
        out_of_stock = 0
        total_revenue = 0
        total_purchases = 0
        
        for agent in simulation.schedule.agents:
            if isinstance(agent, BookAgent):
                total_books += 1
                total_stock += agent.stock
                
                if agent.stock == 0:
                    out_of_stock += 1
                elif agent.stock <= agent.reorder_point:
                    low_stock += 1
                
                total_revenue += agent.total_revenue
                total_purchases += agent.sales_count
        
        # Count agent activities
        active_customers = 0
        customers_shopping = 0
        employees_restocking = 0
        
        for agent in simulation.schedule.agents:
            if isinstance(agent, CustomerAgent):
                if agent.active:
                    active_customers += 1
                if agent.budget >= 5.0:  # Has budget to shop
                    customers_shopping += 1
            elif isinstance(agent, EmployeeAgent):
                if getattr(agent, 'state', '') == 'restocking':
                    employees_restocking += 1
        
        # Get message bus and rule metrics
        messages_sent = simulation.message_bus.statistics.get('published', 0)
        messages_delivered = simulation.message_bus.statistics.get('delivered', 0)
        rules_applied = getattr(simulation, 'last_rules_applied', 0)
        rules_triggered = getattr(simulation, 'last_rules_triggered', 0)
        
        # Calculate average stock
        avg_stock = total_stock / total_books if total_books > 0 else 0
        
        return jsonify({
            'total_books': total_books,
            'total_revenue': round(total_revenue, 2),
            'total_purchases': total_purchases,
            'active_customers': active_customers,
            'current_stock': total_stock,
            'low_stock_alerts': low_stock,
            'out_of_stock': out_of_stock,
            'customers_shopping': customers_shopping,
            'employees_restocking': employees_restocking,
            'rules_applied': rules_applied,
            'rules_triggered': rules_triggered,
            'messages_sent': messages_sent,
            'messages_delivered': messages_delivered,
            'avg_stock_per_book': round(avg_stock, 2)
        })
    except Exception as e:
        print(f"Error getting metrics: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'error': str(e),
            'total_revenue': 0,
            'total_purchases': 0
        }), 500

@app.route('/api/books', methods=['GET'])
def get_books():
    """Get all book agents"""
    global simulation
    
    if simulation is None:
        return jsonify({'books': []})
    
    books = []
    try:
        # Get book agents from schedule
        from src.simulation.run_simulation import BookstoreModel
        from src.agents import BookAgent
        
        for agent in simulation.schedule.agents:
            if isinstance(agent, BookAgent):
                # Sanity check: Sales should never exceed (initial_stock + total_restocked)
                max_possible_sales = agent.initial_stock + agent.total_restocked
                actual_sales = agent.sales_count
                
                # If there's a discrepancy, log it
                if actual_sales > max_possible_sales:
                    print(f"⚠️  WARNING: {agent.title} has sales ({actual_sales}) > available stock ({max_possible_sales})")
                    print(f"   Initial: {agent.initial_stock}, Restocked: {agent.total_restocked}, Current: {agent.stock}")
                
                books.append({
                    'id': agent.isbn,
                    'isbn': agent.isbn,
                    'title': agent.title,
                    'author': agent.author,
                    'genre': agent.genre,
                    'price': float(agent.price),
                    'stock': int(agent.stock),
                    'sales': int(agent.sales_count),
                    'revenue': float(agent.total_revenue),
                    'status': agent.get_status(),
                    'initial_stock': int(agent.initial_stock),
                    'total_restocked': int(agent.total_restocked)
                })
    except Exception as e:
        print(f"Error getting books: {e}")
    
    return jsonify({'books': books})

@app.route('/api/customers', methods=['GET'])
def get_customers():
    """Get all customers"""
    global simulation
    
    if simulation is None:
        return jsonify({'customers': []})
    
    from src.agents import CustomerAgent
    
    customers = []
    for agent in simulation.schedule.agents:
        if isinstance(agent, CustomerAgent):
            # Calculate orders from purchased_books list
            orders_count = len(agent.purchased_books) if hasattr(agent, 'purchased_books') else 0
            
            # Use total_spent attribute if available, otherwise calculate from budget
            if hasattr(agent, 'total_spent'):
                total_spent = agent.total_spent
            else:
                # Fallback calculation
                total_spent = agent.initial_budget - agent.budget if hasattr(agent, 'initial_budget') else 0
            
            customers.append({
                'id': agent.unique_id,
                'name': getattr(agent, 'name', f'Customer {agent.unique_id}'),
                'email': agent.email if hasattr(agent, 'email') else f'customer{agent.unique_id}@example.com',
                'loyalty_points': agent.loyalty_points,
                'orders': orders_count,
                'total_spent': round(total_spent, 2),
                'state': getattr(agent, 'state', 'active' if agent.active else 'idle')
            })
    
    return jsonify({'customers': customers})

@app.route('/api/employees', methods=['GET'])
def get_employees():
    """Get all employee agents"""
    global simulation
    
    if simulation is None:
        return jsonify({'employees': []})
    
    from src.agents import EmployeeAgent
    
    employees = []
    for agent in simulation.schedule.agents:
        # Check for employee agents only
        if isinstance(agent, EmployeeAgent):
            employee_data = {
                'id': agent.unique_id,
                'name': getattr(agent, 'name', f'Employee {agent.unique_id}'),
                'employee_id': f'EMP{agent.unique_id:03d}',
                'position': agent.position,
                'state': getattr(agent, 'state', 'idle'),
                'tasks_completed': getattr(agent, 'books_restocked', 0)
            }
            employees.append(employee_data)
    
    return jsonify({'employees': employees})

@app.route('/api/charts/revenue', methods=['GET'])
def get_revenue_chart_data():
    """Get revenue data for charts from datacollector"""
    global simulation
    
    if simulation is None or not hasattr(simulation, 'datacollector'):
        return jsonify({
            'labels': [],
            'revenue': [],
            'purchases': []
        })
    
    try:
        model_data = simulation.datacollector.get_model_vars_dataframe()
        
        if len(model_data) == 0:
            return jsonify({
                'labels': [],
                'revenue': [],
                'purchases': []
            })
        
        # Sample every N steps for cleaner charts
        sample_rate = max(1, len(model_data) // 20)
        sampled_data = model_data.iloc[::sample_rate]
        
        labels = [f'Step {i}' for i in sampled_data.index.tolist()]
        
        # Use exact column names from datacollector
        revenue = sampled_data.get('total_revenue', sampled_data.get('Total Revenue', [0] * len(labels))).tolist()
        purchases = sampled_data.get('total_purchases', sampled_data.get('Total Purchases', [0] * len(labels))).tolist()
        
        return jsonify({
            'labels': labels,
            'revenue': [round(v, 2) if v else 0 for v in revenue],
            'purchases': [int(v) if v else 0 for v in purchases]
        })
    except Exception as e:
        print(f"Error getting revenue chart data: {e}")
        return jsonify({
            'labels': [],
            'revenue': [],
            'purchases': []
        })

@app.route('/api/charts/inventory', methods=['GET'])
def get_inventory_chart_data():
    """Get inventory data for charts from datacollector"""
    global simulation
    
    if simulation is None or not hasattr(simulation, 'datacollector'):
        return jsonify({
            'labels': [],
            'stock': [],
            'low_stock': [],
            'out_of_stock': []
        })
    
    try:
        model_data = simulation.datacollector.get_model_vars_dataframe()
        
        if len(model_data) == 0:
            return jsonify({
                'labels': [],
                'stock': [],
                'low_stock': [],
                'out_of_stock': []
            })
        
        # Sample every N steps for cleaner charts
        sample_rate = max(1, len(model_data) // 20)
        sampled_data = model_data.iloc[::sample_rate]
        
        labels = [f'Step {i}' for i in sampled_data.index.tolist()]
        
        # Use exact column names from datacollector
        stock = sampled_data.get('total_stock', sampled_data.get('Total Stock', [0] * len(labels))).tolist()
        low_stock = sampled_data.get('low_stock_count', sampled_data.get('Low Stock Count', [0] * len(labels))).tolist()
        out_of_stock = sampled_data.get('out_of_stock_count', sampled_data.get('Out of Stock Count', [0] * len(labels))).tolist()
        
        return jsonify({
            'labels': labels,
            'stock': [int(v) if v else 0 for v in stock],
            'low_stock': [int(v) if v else 0 for v in low_stock],
            'out_of_stock': [int(v) if v else 0 for v in out_of_stock]
        })
    except Exception as e:
        print(f"Error getting inventory chart data: {e}")
        return jsonify({
            'labels': [],
            'stock': [],
            'low_stock': [],
            'out_of_stock': []
        })

@app.route('/api/charts/agents', methods=['GET'])
def get_agents_chart_data():
    """Get agent activity data for charts from datacollector"""
    global simulation
    
    if simulation is None or not hasattr(simulation, 'datacollector'):
        return jsonify({
            'labels': [],
            'shopping': [],
            'restocking': []
        })
    
    try:
        model_data = simulation.datacollector.get_model_vars_dataframe()
        
        if len(model_data) == 0:
            return jsonify({
                'labels': [],
                'shopping': [],
                'restocking': []
            })
        
        # Sample every N steps for cleaner charts
        sample_rate = max(1, len(model_data) // 20)
        sampled_data = model_data.iloc[::sample_rate]
        
        labels = [f'Step {i}' for i in sampled_data.index.tolist()]
        
        # Use exact column names from datacollector
        shopping = sampled_data.get('customers_shopping', sampled_data.get('Customers Shopping', [0] * len(labels))).tolist()
        restocking = sampled_data.get('employees_restocking', sampled_data.get('Employees Restocking', [0] * len(labels))).tolist()
        
        return jsonify({
            'labels': labels,
            'shopping': [int(v) if v else 0 for v in shopping],
            'restocking': [int(v) if v else 0 for v in restocking]
        })
    except Exception as e:
        print(f"Error getting agents chart data: {e}")
        return jsonify({
            'labels': [],
            'shopping': [],
            'restocking': []
        })

@app.route('/api/ontology')
def get_ontology_data():
    """Get ontology structure and data"""
    global simulation
    
    if simulation is None:
        return jsonify({
            'classes': [],
            'object_properties': [],
            'data_properties': [],
            'individuals': [],
            'rules': [],
            'error': 'Simulation not initialized. Please start the simulation first.'
        })
    
    try:
        # Get ontology from simulation
        onto = simulation.get_ontology() if hasattr(simulation, 'get_ontology') else simulation.ontology
        
        if not onto:
            return jsonify({
                'classes': [],
                'object_properties': [],
                'data_properties': [],
                'individuals': [],
                'rules': [],
                'error': 'Ontology not loaded'
            })
        
        # Get classes
        classes = []
        for cls in onto.classes():
            if cls.name and not cls.name.startswith('owl.') and cls.name != 'Thing':
                parent_name = None
                if cls.is_a:
                    parents = [p.name for p in cls.is_a if hasattr(p, 'name') and p.name != 'Thing']
                    parent_name = parents[0] if parents else None
                
                classes.append({
                    'name': cls.name,
                    'parent': parent_name,
                    'instance_count': len(list(cls.instances())),
                    'description': cls.comment[0] if cls.comment else None
                })
        
        # Get object properties
        object_properties = []
        for prop in onto.object_properties():
            if prop.name and not prop.name.startswith('owl.'):
                domain = prop.domain[0].name if prop.domain else None
                range_cls = prop.range[0].name if prop.range else None
                
                object_properties.append({
                    'name': prop.name,
                    'domain': domain,
                    'range': range_cls
                })
        
        # Get data properties
        data_properties = []
        for prop in onto.data_properties():
            if prop.name and not prop.name.startswith('owl.'):
                domain = prop.domain[0].name if prop.domain else None
                range_type = str(prop.range[0]) if prop.range else None
                if range_type:
                    range_type = range_type.split('.')[-1].replace("'>", "")
                
                data_properties.append({
                    'name': prop.name,
                    'domain': domain,
                    'range': range_type
                })
        
        # Get individuals
        individuals = []
        for ind in onto.individuals():
            if ind.name:
                # Get class name
                class_name = ind.is_a[0].name if ind.is_a else 'Unknown'
                
                # Get properties
                properties = {}
                for prop in ind.get_properties():
                    prop_name = prop.name
                    prop_value = getattr(ind, prop_name, None)
                    if prop_value is not None:
                        if isinstance(prop_value, list) and len(prop_value) > 0:
                            prop_value = prop_value[0]
                        if not callable(prop_value):
                            properties[prop_name] = str(prop_value)
                
                individuals.append({
                    'name': ind.name,
                    'class_name': class_name,
                    'properties': properties
                })
        
        # Get SWRL rules
        rules = []
        if hasattr(simulation, 'rule_engine') and simulation.rule_engine:
            # Check if rules is a list or dict
            if isinstance(simulation.rule_engine.rules, list):
                # Rules is a list of rule dictionaries
                for rule_obj in simulation.rule_engine.rules:
                    if isinstance(rule_obj, dict):
                        # Rule is already a dictionary
                        rule_name = rule_obj.get('name', 'Unknown')
                        rule_desc = rule_obj.get('description', '')
                        rule_type = rule_obj.get('type', 'general')
                        
                        # Create a readable rule representation
                        rule_text = f"{rule_desc} (Type: {rule_type})"
                        
                        rules.append({
                            'name': rule_name,
                            'rule': rule_text,
                            'description': rule_desc
                        })
                    else:
                        # Rule is an object
                        rule_name = getattr(rule_obj, 'name', None) or getattr(rule_obj, '__class__', None).__name__
                        rules.append({
                            'name': rule_name,
                            'rule': str(rule_obj) if hasattr(rule_obj, '__str__') else rule_name,
                            'description': getattr(rule_obj, 'description', None) or getattr(rule_obj, 'comment', None)
                        })
            elif isinstance(simulation.rule_engine.rules, dict):
                # Rules is a dict
                for rule_name, rule_obj in simulation.rule_engine.rules.items():
                    rules.append({
                        'name': rule_name,
                        'rule': str(rule_obj) if hasattr(rule_obj, '__str__') else rule_name,
                        'description': getattr(rule_obj, 'comment', None) or getattr(rule_obj, 'label', None)
                    })
        
        return jsonify({
            'classes': classes,
            'object_properties': object_properties,
            'data_properties': data_properties,
            'individuals': individuals,
            'rules': rules
        })
        
    except Exception as e:
        print(f"Error getting ontology data: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'classes': [],
            'object_properties': [],
            'data_properties': [],
            'individuals': [],
            'rules': [],
            'error': str(e)
        })


# ============================================================================
# ONTOLOGY EDITING API ENDPOINTS
# ============================================================================

@app.route('/api/ontology/class/add', methods=['POST'])
def add_ontology_class():
    """
    Add a new class to the ontology.
    
    Request JSON:
    {
        "name": "NewClass",
        "parent": "ParentClass",  // optional, defaults to owl.Thing
        "description": "Description of the class"  // optional
    }
    """
    try:
        data = request.json
        class_name = data.get('name')
        parent_name = data.get('parent', 'Thing')
        description = data.get('description', '')
        
        if not class_name:
            return jsonify({'success': False, 'error': 'Class name is required'}), 400
        
        onto = simulation.get_ontology()
        
        # Check if class already exists
        if hasattr(onto, class_name):
            return jsonify({'success': False, 'error': f'Class {class_name} already exists'}), 400
        
        # Get parent class
        if parent_name == 'Thing':
            parent_class = onto.Thing
        else:
            parent_class = getattr(onto, parent_name, None)
            if not parent_class:
                return jsonify({'success': False, 'error': f'Parent class {parent_name} not found'}), 400
        
        # Create new class
        with onto:
            new_class = types.new_class(class_name, (parent_class,))
            if description:
                new_class.comment = [description]
        
        # Save ontology
        onto.save()
        
        return jsonify({
            'success': True,
            'message': f'Class {class_name} created successfully',
            'class': {
                'name': class_name,
                'parent': parent_name,
                'description': description
            }
        })
        
    except Exception as e:
        print(f"Error adding class: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/ontology/property/add', methods=['POST'])
def add_ontology_property():
    """
    Add a new property to the ontology.
    
    Request JSON:
    {
        "name": "newProperty",
        "type": "object" or "data",
        "domain": "ClassName",
        "range": "ClassName" or "str|int|float|bool",
        "description": "Description"  // optional
    }
    """
    try:
        data = request.json
        prop_name = data.get('name')
        prop_type = data.get('type')  # 'object' or 'data'
        domain_name = data.get('domain')
        range_name = data.get('range')
        description = data.get('description', '')
        
        if not all([prop_name, prop_type, domain_name, range_name]):
            return jsonify({'success': False, 'error': 'Name, type, domain, and range are required'}), 400
        
        onto = simulation.get_ontology()
        
        # Check if property already exists
        if hasattr(onto, prop_name):
            return jsonify({'success': False, 'error': f'Property {prop_name} already exists'}), 400
        
        # Get domain class
        domain_class = getattr(onto, domain_name, None)
        if not domain_class:
            return jsonify({'success': False, 'error': f'Domain class {domain_name} not found'}), 400
        
        with onto:
            if prop_type == 'object':
                # Object property - range is a class
                range_class = getattr(onto, range_name, None)
                if not range_class:
                    return jsonify({'success': False, 'error': f'Range class {range_name} not found'}), 400
                
                new_prop = types.new_class(prop_name, (onto.ObjectProperty,))
                new_prop.domain = [domain_class]
                new_prop.range = [range_class]
                
            elif prop_type == 'data':
                # Data property - range is a datatype
                type_map = {
                    'str': str,
                    'int': int,
                    'float': float,
                    'bool': bool,
                    'datetime': datetime
                }
                range_type = type_map.get(range_name)
                if not range_type:
                    return jsonify({'success': False, 'error': f'Invalid data type: {range_name}'}), 400
                
                new_prop = types.new_class(prop_name, (onto.DataProperty,))
                new_prop.domain = [domain_class]
                new_prop.range = [range_type]
            else:
                return jsonify({'success': False, 'error': 'Type must be "object" or "data"'}), 400
            
            if description:
                new_prop.comment = [description]
        
        # Save ontology
        onto.save()
        
        return jsonify({
            'success': True,
            'message': f'Property {prop_name} created successfully',
            'property': {
                'name': prop_name,
                'type': prop_type,
                'domain': domain_name,
                'range': range_name,
                'description': description
            }
        })
        
    except Exception as e:
        print(f"Error adding property: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/ontology/individual/add', methods=['POST'])
def add_ontology_individual():
    """
    Add a new individual to the ontology.
    
    Request JSON:
    {
        "name": "individual_1",
        "class": "ClassName",
        "properties": {
            "propertyName": "value",
            ...
        }
    }
    """
    try:
        data = request.json
        ind_name = data.get('name')
        class_name = data.get('class')
        properties = data.get('properties', {})
        
        if not all([ind_name, class_name]):
            return jsonify({'success': False, 'error': 'Name and class are required'}), 400
        
        onto = simulation.get_ontology()
        
        # Check if individual already exists
        if hasattr(onto, ind_name):
            return jsonify({'success': False, 'error': f'Individual {ind_name} already exists'}), 400
        
        # Get class
        onto_class = getattr(onto, class_name, None)
        if not onto_class:
            return jsonify({'success': False, 'error': f'Class {class_name} not found'}), 400
        
        with onto:
            # Create individual
            new_individual = onto_class(ind_name)
            
            # Set properties
            for prop_name, value in properties.items():
                if hasattr(new_individual, prop_name):
                    setattr(new_individual, prop_name, value)
        
        # Save ontology
        onto.save()
        
        return jsonify({
            'success': True,
            'message': f'Individual {ind_name} created successfully',
            'individual': {
                'name': ind_name,
                'class': class_name,
                'properties': properties
            }
        })
        
    except Exception as e:
        print(f"Error adding individual: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/ontology/individual/update', methods=['POST'])
def update_ontology_individual():
    """
    Update properties of an existing individual.
    
    Request JSON:
    {
        "name": "individual_1",
        "properties": {
            "propertyName": "newValue",
            ...
        }
    }
    """
    try:
        data = request.json
        ind_name = data.get('name')
        properties = data.get('properties', {})
        
        if not ind_name:
            return jsonify({'success': False, 'error': 'Individual name is required'}), 400
        
        onto = simulation.get_ontology()
        
        # Find individual
        individual = getattr(onto, ind_name, None)
        if not individual:
            return jsonify({'success': False, 'error': f'Individual {ind_name} not found'}), 400
        
        with onto:
            # Update properties
            for prop_name, value in properties.items():
                if hasattr(individual, prop_name):
                    setattr(individual, prop_name, value)
                else:
                    return jsonify({'success': False, 'error': f'Property {prop_name} not found'}), 400
        
        # Save ontology
        onto.save()
        
        return jsonify({
            'success': True,
            'message': f'Individual {ind_name} updated successfully',
            'individual': {
                'name': ind_name,
                'properties': properties
            }
        })
        
    except Exception as e:
        print(f"Error updating individual: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/ontology/individual/delete', methods=['POST'])
def delete_ontology_individual():
    """
    Delete an individual from the ontology.
    
    Request JSON:
    {
        "name": "individual_1"
    }
    """
    try:
        data = request.json
        ind_name = data.get('name')
        
        if not ind_name:
            return jsonify({'success': False, 'error': 'Individual name is required'}), 400
        
        onto = simulation.get_ontology()
        
        # Find individual
        individual = getattr(onto, ind_name, None)
        if not individual:
            return jsonify({'success': False, 'error': f'Individual {ind_name} not found'}), 400
        
        with onto:
            destroy_entity(individual)
        
        # Save ontology
        onto.save()
        
        return jsonify({
            'success': True,
            'message': f'Individual {ind_name} deleted successfully'
        })
        
    except Exception as e:
        print(f"Error deleting individual: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/ontology/export', methods=['GET'])
def export_ontology():
    """
    Export the ontology in various formats.
    
    Query params:
    ?format=owl|rdf|turtle|nt (default: owl)
    """
    try:
        format_type = request.args.get('format', 'owl').lower()
        onto = simulation.get_ontology()
        
        # Create temporary file
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix=f'.{format_type}') as tmp:
            tmp_path = tmp.name
        
        # Save ontology in requested format
        if format_type == 'owl':
            onto.save(file=tmp_path, format="rdfxml")
            mimetype = 'application/rdf+xml'
        elif format_type == 'rdf':
            onto.save(file=tmp_path, format="rdfxml")
            mimetype = 'application/rdf+xml'
        elif format_type == 'turtle':
            onto.save(file=tmp_path, format="turtle")
            mimetype = 'text/turtle'
        elif format_type == 'nt':
            onto.save(file=tmp_path, format="ntriples")
            mimetype = 'application/n-triples'
        else:
            return jsonify({'success': False, 'error': 'Invalid format'}), 400
        
        # Read file and send
        with open(tmp_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Clean up
        os.unlink(tmp_path)
        
        return Response(
            content,
            mimetype=mimetype,
            headers={
                'Content-Disposition': f'attachment; filename=bookstore_ontology.{format_type}'
            }
        )
        
    except Exception as e:
        print(f"Error exporting ontology: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/ontology/validate', methods=['GET'])
def validate_ontology():
    """
    Validate the ontology for consistency.
    """
    try:
        onto = simulation.get_ontology()
        
        # Run reasoner
        from owlready2 import sync_reasoner_pellet
        
        issues = []
        try:
            with onto:
                sync_reasoner_pellet(infer_property_values=True, infer_data_property_values=True)
            is_consistent = True
        except Exception as e:
            is_consistent = False
            issues.append(str(e))
        
        return jsonify({
            'success': True,
            'is_consistent': is_consistent,
            'issues': issues
        })
        
    except Exception as e:
        print(f"Error validating ontology: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/reports/download', methods=['GET'])
def download_report():
    """Download report in specified format"""
    report_format = request.args.get('format', 'pdf').lower()
    report_type = request.args.get('type', 'overview').lower()
    
    # Collect report data
    report_data = _collect_report_data(report_type)
    
    # Generate filename
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"bookstore_report_{report_type}_{timestamp}"
    
    try:
        if report_format == 'csv':
            return _generate_csv_report(report_data, filename)
        elif report_format == 'json':
            return _generate_json_report(report_data, filename)
        elif report_format == 'excel':
            return _generate_excel_report(report_data, filename)
        elif report_format == 'pdf':
            return _generate_pdf_report(report_data, filename)
        elif report_format == 'html':
            return _generate_html_report(report_data, filename, report_type)
        else:
            return jsonify({'error': 'Invalid format'}), 400
    except Exception as e:
        print(f"Error generating {report_format} report: {e}")
        return jsonify({'error': str(e)}), 500

def _collect_report_data(report_type):
    """Collect data for the specified report type"""
    global simulation
    
    data = {
        'type': report_type,
        'timestamp': datetime.now().isoformat(),
        'simulation_step': current_step if simulation else 0
    }
    
    if simulation is None:
        data['metrics'] = {}
        data['books'] = []
        data['customers'] = []
        data['employees'] = []
        return data
    
    try:
        from src.agents import BookAgent, CustomerAgent, EmployeeAgent
        
        # Collect metrics
        if hasattr(simulation, 'datacollector') and simulation.datacollector:
            model_data = simulation.datacollector.get_model_vars_dataframe()
            if len(model_data) > 0:
                latest = model_data.iloc[-1]
                data['metrics'] = {
                    'total_books': int(latest.get('total_books', 0)),
                    'total_revenue': float(latest.get('total_revenue', 0)),
                    'total_purchases': int(latest.get('total_purchases', 0)),
                    'total_stock': int(latest.get('total_stock', 0)),
                    'low_stock_count': int(latest.get('low_stock_count', 0)),
                    'out_of_stock_count': int(latest.get('out_of_stock_count', 0)),
                    'active_customers': int(latest.get('active_customers', 0)),
                    'customers_shopping': int(latest.get('customers_shopping', 0)),
                    'employees_restocking': int(latest.get('employees_restocking', 0))
                }
        
        # Collect books data
        data['books'] = []
        for agent in simulation.schedule.agents:
            if isinstance(agent, BookAgent):
                data['books'].append({
                    'isbn': agent.isbn,
                    'title': agent.title,
                    'author': agent.author,
                    'genre': agent.genre,
                    'price': float(agent.price),
                    'stock': int(agent.stock),
                    'sales': int(agent.sales_count),
                    'revenue': float(agent.total_revenue)
                })
        
        # Collect customers data
        data['customers'] = []
        for agent in simulation.schedule.agents:
            if isinstance(agent, CustomerAgent):
                data['customers'].append({
                    'id': agent.unique_id,
                    'name': agent.name,
                    'email': agent.email if hasattr(agent, 'email') else '',
                    'loyalty_points': agent.loyalty_points,
                    'orders': len(agent.purchased_books),
                    'total_spent': float(agent.total_spent) if hasattr(agent, 'total_spent') else 0
                })
        
        # Collect employees data
        data['employees'] = []
        for agent in simulation.schedule.agents:
            if isinstance(agent, EmployeeAgent):
                data['employees'].append({
                    'id': agent.unique_id,
                    'name': agent.name,
                    'position': agent.position,
                    'books_restocked': agent.books_restocked
                })
                
    except Exception as e:
        print(f"Error collecting report data: {e}")
        data['error'] = str(e)
    
    return data

def _generate_csv_report(data, filename):
    """Generate CSV format report with all tables"""
    output = io.StringIO()
    
    # Write summary
    writer = csv.writer(output)
    writer.writerow(['Bookstore Management System Report'])
    writer.writerow(['Report Type:', data['type']])
    writer.writerow(['Generated:', data['timestamp']])
    writer.writerow(['Simulation Step:', data['simulation_step']])
    writer.writerow([])
    
    # Write metrics
    if 'metrics' in data and data['metrics']:
        writer.writerow(['PERFORMANCE METRICS'])
        writer.writerow(['Metric', 'Value'])
        for key, value in data['metrics'].items():
            formatted_value = f"${value:,.2f}" if 'revenue' in key.lower() else f"{value:,}"
            writer.writerow([key.replace('_', ' ').title(), formatted_value])
        writer.writerow([])
    
    # Write books data
    if data.get('books'):
        writer.writerow([f'BOOKS INVENTORY ({len(data["books"])} titles)'])
        writer.writerow(['ISBN', 'Title', 'Author', 'Genre', 'Price', 'Stock', 'Sales', 'Revenue'])
        for book in data['books']:
            writer.writerow([
                book['isbn'], book['title'], book['author'], book['genre'],
                f"${book['price']:.2f}", book['stock'], book['sales'], f"${book['revenue']:.2f}"
            ])
        
        # Books summary
        total_stock = sum(book['stock'] for book in data['books'])
        total_sales = sum(book['sales'] for book in data['books'])
        total_revenue = sum(book['revenue'] for book in data['books'])
        writer.writerow([])
        writer.writerow(['Summary', f'Total Stock: {total_stock:,}', f'Total Sales: {total_sales:,}', 
                        f'Total Revenue: ${total_revenue:,.2f}'])
        writer.writerow([])
    
    # Write customers data
    if data.get('customers'):
        writer.writerow([f'CUSTOMERS ({len(data["customers"])} total)'])
        writer.writerow(['ID', 'Name', 'Email', 'Loyalty Points', 'Orders', 'Total Spent'])
        for customer in data['customers']:
            writer.writerow([
                customer['id'], customer['name'], customer['email'],
                customer['loyalty_points'], customer['orders'], f"${customer['total_spent']:.2f}"
            ])
        
        # Customers summary
        total_orders = sum(customer['orders'] for customer in data['customers'])
        total_spent = sum(customer['total_spent'] for customer in data['customers'])
        avg_spent = total_spent / len(data['customers']) if data['customers'] else 0
        writer.writerow([])
        writer.writerow(['Summary', f'Total Orders: {total_orders:,}', f'Total Spent: ${total_spent:,.2f}', 
                        f'Avg per Customer: ${avg_spent:.2f}'])
        writer.writerow([])
    
    # Write employees data
    if data.get('employees'):
        writer.writerow([f'EMPLOYEES ({len(data["employees"])} total)'])
        writer.writerow(['ID', 'Name', 'Position', 'Books Restocked'])
        for employee in data['employees']:
            writer.writerow([
                employee['id'], employee['name'], employee['position'], employee['books_restocked']
            ])
        
        # Employees summary
        total_restocked = sum(employee['books_restocked'] for employee in data['employees'])
        avg_restocked = total_restocked / len(data['employees']) if data['employees'] else 0
        writer.writerow([])
        writer.writerow(['Summary', f'Total Books Restocked: {total_restocked:,}', 
                        f'Avg per Employee: {avg_restocked:.1f}'])
    
    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'{filename}.csv'
    )

def _generate_json_report(data, filename):
    """Generate JSON format report"""
    json_str = json.dumps(data, indent=2)
    return send_file(
        io.BytesIO(json_str.encode('utf-8')),
        mimetype='application/json',
        as_attachment=True,
        download_name=f'{filename}.json'
    )

def _generate_excel_report(data, filename):
    """Generate Excel format report with all tables using openpyxl"""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        
        # Create workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Report"
        
        # Define colors matching webapp
        purple_fill = PatternFill(start_color="A855F7", end_color="A855F7", fill_type="solid")
        orange_fill = PatternFill(start_color="FB923C", end_color="FB923C", fill_type="solid")
        green_fill = PatternFill(start_color="4ADE80", end_color="4ADE80", fill_type="solid")
        white_font = Font(color="FFFFFF", bold=True)
        bold_font = Font(bold=True)
        
        # Alignment
        center_align = Alignment(horizontal="center", vertical="center")
        right_align = Alignment(horizontal="right", vertical="center")
        
        row = 1
        
        # Title
        ws.merge_cells(f'A{row}:H{row}')
        title_cell = ws[f'A{row}']
        title_cell.value = "📊 Bookstore Management System Report"
        title_cell.font = Font(size=16, bold=True, color="A855F7")
        title_cell.alignment = center_align
        row += 2
        
        # Metadata
        ws[f'A{row}'] = "Report Type:"
        ws[f'B{row}'] = data['type'].title()
        ws[f'D{row}'] = "Generated:"
        ws[f'E{row}'] = data['timestamp'][:19]
        ws[f'A{row}'].font = bold_font
        ws[f'D{row}'].font = bold_font
        row += 1
        
        ws[f'A{row}'] = "Simulation Step:"
        ws[f'B{row}'] = data['simulation_step']
        ws[f'A{row}'].font = bold_font
        row += 2
        
        # Metrics
        if 'metrics' in data and data['metrics']:
            ws.merge_cells(f'A{row}:B{row}')
            ws[f'A{row}'] = "📈 PERFORMANCE METRICS"
            ws[f'A{row}'].font = Font(size=14, bold=True, color="A855F7")
            row += 1
            
            colors_list = [purple_fill, orange_fill, green_fill]
            for idx, (key, value) in enumerate(data['metrics'].items()):
                formatted_value = f"${value:,.2f}" if 'revenue' in key.lower() else f"{value:,}"
                ws[f'A{row}'] = key.replace('_', ' ').title()
                ws[f'B{row}'] = formatted_value
                ws[f'A{row}'].font = bold_font
                ws[f'B{row}'].font = bold_font
                ws[f'A{row}'].fill = colors_list[idx % 3]
                ws[f'B{row}'].fill = colors_list[idx % 3]
                ws[f'A{row}'].font = white_font
                ws[f'B{row}'].font = white_font
                ws[f'A{row}'].alignment = center_align
                ws[f'B{row}'].alignment = center_align
                row += 1
            row += 1
        
        # Books Inventory
        if data.get('books'):
            ws.merge_cells(f'A{row}:H{row}')
            ws[f'A{row}'] = f"📚 BOOKS INVENTORY ({len(data['books'])} titles)"
            ws[f'A{row}'].font = Font(size=14, bold=True, color="A855F7")
            row += 1
            
            # Headers
            headers = ['ISBN', 'Title', 'Author', 'Genre', 'Price', 'Stock', 'Sales', 'Revenue']
            for col_idx, header in enumerate(headers, 1):
                cell = ws.cell(row=row, column=col_idx, value=header)
                cell.fill = purple_fill
                cell.font = white_font
                cell.alignment = center_align
            row += 1
            
            # Data
            for book in data['books']:
                ws[f'A{row}'] = book['isbn']
                ws[f'B{row}'] = book['title']
                ws[f'C{row}'] = book['author']
                ws[f'D{row}'] = book['genre']
                ws[f'E{row}'] = book['price']
                ws[f'F{row}'] = book['stock']
                ws[f'G{row}'] = book['sales']
                ws[f'H{row}'] = book['revenue']
                ws[f'E{row}'].number_format = '$#,##0.00'
                ws[f'H{row}'].number_format = '$#,##0.00'
                ws[f'E{row}'].alignment = right_align
                ws[f'F{row}'].alignment = center_align
                ws[f'G{row}'].alignment = center_align
                ws[f'H{row}'].alignment = right_align
                row += 1
            
            # Summary
            total_stock = sum(book['stock'] for book in data['books'])
            total_sales = sum(book['sales'] for book in data['books'])
            total_revenue = sum(book['revenue'] for book in data['books'])
            
            ws[f'A{row}'] = "SUMMARY"
            ws[f'B{row}'] = f"Total Stock: {total_stock:,}"
            ws[f'D{row}'] = f"Total Sales: {total_sales:,}"
            ws[f'F{row}'] = f"Total Revenue:"
            ws[f'G{row}'] = total_revenue
            ws[f'A{row}'].font = white_font
            ws[f'B{row}'].font = white_font
            ws[f'D{row}'].font = white_font
            ws[f'F{row}'].font = white_font
            ws[f'G{row}'].font = white_font
            ws[f'A{row}'].fill = green_fill
            ws[f'B{row}'].fill = green_fill
            ws[f'D{row}'].fill = green_fill
            ws[f'F{row}'].fill = green_fill
            ws[f'G{row}'].fill = green_fill
            ws[f'G{row}'].number_format = '$#,##0.00'
            row += 2
        
        # Customers
        if data.get('customers'):
            ws.merge_cells(f'A{row}:F{row}')
            ws[f'A{row}'] = f"👥 CUSTOMERS ({len(data['customers'])} total)"
            ws[f'A{row}'].font = Font(size=14, bold=True, color="FB923C")
            row += 1
            
            # Headers
            headers = ['ID', 'Name', 'Email', 'Loyalty Points', 'Orders', 'Total Spent']
            for col_idx, header in enumerate(headers, 1):
                cell = ws.cell(row=row, column=col_idx, value=header)
                cell.fill = orange_fill
                cell.font = white_font
                cell.alignment = center_align
            row += 1
            
            # Data
            for customer in data['customers']:
                ws[f'A{row}'] = customer['id']
                ws[f'B{row}'] = customer['name']
                ws[f'C{row}'] = customer['email']
                ws[f'D{row}'] = customer['loyalty_points']
                ws[f'E{row}'] = customer['orders']
                ws[f'F{row}'] = customer['total_spent']
                ws[f'A{row}'].alignment = center_align
                ws[f'D{row}'].alignment = center_align
                ws[f'E{row}'].alignment = center_align
                ws[f'F{row}'].number_format = '$#,##0.00'
                ws[f'F{row}'].alignment = right_align
                row += 1
            
            # Summary
            total_orders = sum(customer['orders'] for customer in data['customers'])
            total_spent = sum(customer['total_spent'] for customer in data['customers'])
            avg_spent = total_spent / len(data['customers']) if data['customers'] else 0
            
            ws[f'A{row}'] = "SUMMARY"
            ws[f'B{row}'] = f"Total Orders: {total_orders:,}"
            ws[f'D{row}'] = f"Total Spent:"
            ws[f'E{row}'] = total_spent
            ws[f'A{row}'].font = white_font
            ws[f'B{row}'].font = white_font
            ws[f'D{row}'].font = white_font
            ws[f'E{row}'].font = white_font
            ws[f'A{row}'].fill = purple_fill
            ws[f'B{row}'].fill = purple_fill
            ws[f'D{row}'].fill = purple_fill
            ws[f'E{row}'].fill = purple_fill
            ws[f'E{row}'].number_format = '$#,##0.00'
            row += 2
        
        # Employees
        if data.get('employees'):
            ws.merge_cells(f'A{row}:D{row}')
            ws[f'A{row}'] = f"👔 EMPLOYEES ({len(data['employees'])} total)"
            ws[f'A{row}'].font = Font(size=14, bold=True, color="4ADE80")
            row += 1
            
            # Headers
            headers = ['ID', 'Name', 'Position', 'Books Restocked']
            for col_idx, header in enumerate(headers, 1):
                cell = ws.cell(row=row, column=col_idx, value=header)
                cell.fill = green_fill
                cell.font = white_font
                cell.alignment = center_align
            row += 1
            
            # Data
            for employee in data['employees']:
                ws[f'A{row}'] = employee['id']
                ws[f'B{row}'] = employee['name']
                ws[f'C{row}'] = employee['position']
                ws[f'D{row}'] = employee['books_restocked']
                ws[f'A{row}'].alignment = center_align
                ws[f'D{row}'].alignment = center_align
                row += 1
            
            # Summary
            total_restocked = sum(employee['books_restocked'] for employee in data['employees'])
            avg_restocked = total_restocked / len(data['employees']) if data['employees'] else 0
            
            ws[f'A{row}'] = "SUMMARY"
            ws[f'B{row}'] = f"Total Restocked: {total_restocked:,}"
            ws[f'D{row}'] = f"Avg per Employee: {avg_restocked:.1f}"
            ws[f'A{row}'].font = white_font
            ws[f'B{row}'].font = white_font
            ws[f'D{row}'].font = white_font
            ws[f'A{row}'].fill = orange_fill
            ws[f'B{row}'].fill = orange_fill
            ws[f'D{row}'].fill = orange_fill
        
        # Adjust column widths
        ws.column_dimensions['A'].width = 15
        ws.column_dimensions['B'].width = 30
        ws.column_dimensions['C'].width = 25
        ws.column_dimensions['D'].width = 20
        ws.column_dimensions['E'].width = 12
        ws.column_dimensions['F'].width = 12
        ws.column_dimensions['G'].width = 12
        ws.column_dimensions['H'].width = 15
        
        # Save to buffer
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        
        return send_file(
            buffer,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=f'{filename}.xlsx'
        )
        
    except ImportError:
        # Fallback to CSV if openpyxl is not installed
        print("openpyxl not available, generating CSV instead")
        return _generate_excel_fallback_csv(data, filename)

def _generate_excel_fallback_csv(data, filename):
    """Fallback CSV format when openpyxl is not available"""
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Title
    writer.writerow(['Bookstore Management System Report'])
    writer.writerow(['Report Type:', data['type']])
    writer.writerow(['Generated:', data['timestamp'][:19]])
    writer.writerow(['Simulation Step:', data['simulation_step']])
    writer.writerow([])
    
    # Metrics
    if 'metrics' in data and data['metrics']:
        writer.writerow(['PERFORMANCE METRICS'])
        for key, value in data['metrics'].items():
            formatted_value = f"${value:,.2f}" if 'revenue' in key.lower() else f"{value:,}"
            writer.writerow([key.replace('_', ' ').title(), formatted_value])
        writer.writerow([])
    
    # Books
    if data.get('books'):
        writer.writerow([f'BOOKS INVENTORY ({len(data["books"])} titles)'])
        writer.writerow(['ISBN', 'Title', 'Author', 'Genre', 'Price', 'Stock', 'Sales', 'Revenue'])
        for book in data['books']:
            writer.writerow([
                book['isbn'], book['title'], book['author'], book['genre'],
                f"${book['price']:.2f}", book['stock'], book['sales'], f"${book['revenue']:.2f}"
            ])
        
        total_stock = sum(book['stock'] for book in data['books'])
        total_sales = sum(book['sales'] for book in data['books'])
        total_revenue = sum(book['revenue'] for book in data['books'])
        writer.writerow([])
        writer.writerow(['SUMMARY', f'Total Stock: {total_stock:,}', f'Total Sales: {total_sales:,}', 
                        f'Total Revenue: ${total_revenue:,.2f}'])
        writer.writerow([])
    
    # Customers
    if data.get('customers'):
        writer.writerow([f'CUSTOMERS ({len(data["customers"])} total)'])
        writer.writerow(['ID', 'Name', 'Email', 'Loyalty Points', 'Orders', 'Total Spent'])
        for customer in data['customers']:
            writer.writerow([
                customer['id'], customer['name'], customer['email'],
                customer['loyalty_points'], customer['orders'], f"${customer['total_spent']:.2f}"
            ])
        
        total_orders = sum(customer['orders'] for customer in data['customers'])
        total_spent = sum(customer['total_spent'] for customer in data['customers'])
        avg_spent = total_spent / len(data['customers']) if data['customers'] else 0
        writer.writerow([])
        writer.writerow(['SUMMARY', f'Total Orders: {total_orders:,}', f'Total Spent: ${total_spent:,.2f}', 
                        f'Avg per Customer: ${avg_spent:.2f}'])
        writer.writerow([])
    
    # Employees
    if data.get('employees'):
        writer.writerow([f'EMPLOYEES ({len(data["employees"])} total)'])
        writer.writerow(['ID', 'Name', 'Position', 'Books Restocked'])
        for employee in data['employees']:
            writer.writerow([
                employee['id'], employee['name'], employee['position'], employee['books_restocked']
            ])
        
        total_restocked = sum(employee['books_restocked'] for employee in data['employees'])
        avg_restocked = total_restocked / len(data['employees']) if data['employees'] else 0
        writer.writerow([])
        writer.writerow(['SUMMARY', f'Total Restocked: {total_restocked:,}', 
                        f'Avg per Employee: {avg_restocked:.1f}'])
    
    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'{filename}.csv'
    )

def _generate_pdf_report(data, filename):
    """Generate comprehensive PDF format report with colored tables matching webapp design"""
    try:
        from reportlab.lib.pagesizes import letter, A4
        from reportlab.lib import colors
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
        from reportlab.pdfgen import canvas as pdfcanvas
    except ImportError:
        return _generate_text_pdf_fallback(data, filename)
    
    try:
        buffer = io.BytesIO()
        
        # Create PDF with custom page template
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=0.5*inch,
            leftMargin=0.5*inch,
            topMargin=0.75*inch,
            bottomMargin=0.5*inch
        )
        
        # Custom colors matching webapp
        purple = colors.Color(168/255, 85/255, 247/255)  # #a855f7
        purple_dark = colors.Color(126/255, 34/255, 206/255)  # #7e22ce
        orange = colors.Color(251/255, 146/255, 60/255)  # #fb923c
        green = colors.Color(74/255, 222/255, 128/255)  # #4ade80
        dark_bg = colors.Color(30/255, 30/255, 30/255)  # #1e1e1e
        text_light = colors.Color(245/255, 245/255, 245/255)  # #f5f5f5
        text_muted = colors.Color(115/255, 115/255, 115/255)  # #737373
        
        # Styles
        styles = getSampleStyleSheet()
        
        # Custom title style
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=purple,
            spaceAfter=20,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        
        # Section header style
        section_style = ParagraphStyle(
            'SectionHeader',
            parent=styles['Heading2'],
            fontSize=16,
            textColor=purple_dark,
            spaceAfter=12,
            spaceBefore=20,
            fontName='Helvetica-Bold'
        )
        
        # Subsection style
        subsection_style = ParagraphStyle(
            'SubsectionHeader',
            parent=styles['Heading3'],
            fontSize=12,
            textColor=orange,
            spaceAfter=8,
            spaceBefore=12,
            fontName='Helvetica-Bold'
        )
        
        # Normal text style
        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=styles['Normal'],
            fontSize=10,
            textColor=colors.black,
            spaceAfter=6
        )
        
        # Build PDF content
        story = []
        
        # Title
        story.append(Paragraph("📊 Bookstore Management System Report", title_style))
        story.append(Spacer(1, 0.2*inch))
        
        # Metadata
        metadata = [
            [f"Report Type: {data['type'].title()}", f"Generated: {data['timestamp'][:19]}"],
            [f"Simulation Step: {data['simulation_step']}", ""]
        ]
        metadata_table = Table(metadata, colWidths=[3.5*inch, 3.5*inch])
        metadata_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('TEXTCOLOR', (0, 0), (-1, -1), text_muted),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(metadata_table)
        story.append(Spacer(1, 0.3*inch))
        
        # Metrics Section (Stat Cards)
        if 'metrics' in data and data['metrics']:
            story.append(Paragraph("📈 Performance Metrics", section_style))
            
            # Create stat cards grid
            metrics_data = []
            metrics_items = list(data['metrics'].items())
            
            # Group metrics into rows of 2
            for i in range(0, len(metrics_items), 2):
                row = []
                for j in range(2):
                    if i + j < len(metrics_items):
                        key, value = metrics_items[i + j]
                        # Format value
                        if 'revenue' in key.lower():
                            formatted_value = f"${value:,.2f}"
                        else:
                            formatted_value = f"{value:,}"
                        
                        cell_content = f"{key.replace('_', ' ').title()}\n{formatted_value}"
                        row.append(cell_content)
                    else:
                        row.append("")
                metrics_data.append(row)
            
            metrics_table = Table(metrics_data, colWidths=[3.5*inch, 3.5*inch])
            
            # Determine color based on index
            table_styles = [
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 11),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('PADDING', (0, 0), (-1, -1), 12),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.white),
            ]
            
            # Apply alternating colors (purple, orange, green)
            colors_list = [purple, orange, green]
            for idx, row in enumerate(metrics_data):
                for col in range(2):
                    color_idx = ((idx * 2) + col) % 3
                    table_styles.append(('BACKGROUND', (col, idx), (col, idx), colors_list[color_idx]))
            
            metrics_table.setStyle(TableStyle(table_styles))
            story.append(metrics_table)
            story.append(Spacer(1, 0.3*inch))
        
        # Books Inventory Table
        if data.get('books'):
            story.append(Paragraph(f"📚 Books Inventory ({len(data['books'])} titles)", section_style))
            
            # Table headers
            books_data = [['ISBN', 'Title', 'Author', 'Genre', 'Price', 'Stock', 'Sales', 'Revenue']]
            
            # Table rows
            for book in data['books']:
                books_data.append([
                    book['isbn'][:13],  # Truncate if needed
                    book['title'][:25],  # Truncate long titles
                    book['author'][:20],
                    book['genre'][:12],
                    f"${book['price']:.2f}",
                    str(book['stock']),
                    str(book['sales']),
                    f"${book['revenue']:.2f}"
                ])
            
            # Create table with appropriate column widths
            books_table = Table(books_data, colWidths=[
                0.8*inch, 1.5*inch, 1.2*inch, 0.8*inch, 
                0.6*inch, 0.5*inch, 0.5*inch, 0.8*inch
            ])
            
            # Apply styling
            books_table.setStyle(TableStyle([
                # Header row
                ('BACKGROUND', (0, 0), (-1, 0), purple),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 9),
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
                ('TOPPADDING', (0, 0), (-1, 0), 10),
                
                # Data rows
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('ALIGN', (0, 1), (-1, -1), 'LEFT'),
                ('ALIGN', (4, 1), (-1, -1), 'RIGHT'),  # Align numbers right
                ('PADDING', (0, 1), (-1, -1), 6),
                
                # Grid
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('LINEBELOW', (0, 0), (-1, 0), 2, purple_dark),
                
                # Alternating row colors
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.Color(0.95, 0.95, 0.95)]),
            ]))
            
            story.append(books_table)
            
            # Books summary
            total_stock = sum(book['stock'] for book in data['books'])
            total_sales = sum(book['sales'] for book in data['books'])
            total_revenue = sum(book['revenue'] for book in data['books'])
            
            summary_data = [[
                f"Total Stock: {total_stock:,}",
                f"Total Sales: {total_sales:,}",
                f"Total Revenue: ${total_revenue:,.2f}"
            ]]
            summary_table = Table(summary_data, colWidths=[2.33*inch, 2.33*inch, 2.33*inch])
            summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), green),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.white),
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('PADDING', (0, 0), (-1, -1), 10),
            ]))
            story.append(Spacer(1, 0.1*inch))
            story.append(summary_table)
            story.append(Spacer(1, 0.3*inch))
        
        # Customers Table
        if data.get('customers'):
            story.append(Paragraph(f"👥 Customers ({len(data['customers'])} total)", section_style))
            
            # Table headers
            customers_data = [['ID', 'Name', 'Email', 'Loyalty Pts', 'Orders', 'Total Spent']]
            
            # Table rows
            for customer in data['customers']:
                customers_data.append([
                    str(customer['id']),
                    customer['name'][:25],
                    customer['email'][:30],
                    str(customer['loyalty_points']),
                    str(customer['orders']),
                    f"${customer['total_spent']:.2f}"
                ])
            
            customers_table = Table(customers_data, colWidths=[
                0.5*inch, 1.8*inch, 2.2*inch, 0.8*inch, 0.7*inch, 1*inch
            ])
            
            customers_table.setStyle(TableStyle([
                # Header row
                ('BACKGROUND', (0, 0), (-1, 0), orange),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 9),
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
                ('TOPPADDING', (0, 0), (-1, 0), 10),
                
                # Data rows
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('ALIGN', (0, 1), (0, -1), 'CENTER'),  # ID centered
                ('ALIGN', (3, 1), (-1, -1), 'CENTER'),  # Numbers centered
                ('PADDING', (0, 1), (-1, -1), 6),
                
                # Grid
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('LINEBELOW', (0, 0), (-1, 0), 2, colors.Color(234/255, 88/255, 12/255)),
                
                # Alternating row colors
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.Color(0.95, 0.95, 0.95)]),
            ]))
            
            story.append(customers_table)
            
            # Customers summary
            total_orders = sum(customer['orders'] for customer in data['customers'])
            total_spent = sum(customer['total_spent'] for customer in data['customers'])
            avg_spent = total_spent / len(data['customers']) if data['customers'] else 0
            
            summary_data = [[
                f"Total Orders: {total_orders:,}",
                f"Total Spent: ${total_spent:,.2f}",
                f"Avg per Customer: ${avg_spent:.2f}"
            ]]
            summary_table = Table(summary_data, colWidths=[2.33*inch, 2.33*inch, 2.33*inch])
            summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), purple),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.white),
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('PADDING', (0, 0), (-1, -1), 10),
            ]))
            story.append(Spacer(1, 0.1*inch))
            story.append(summary_table)
            story.append(Spacer(1, 0.3*inch))
        
        # Employees Table
        if data.get('employees'):
            story.append(Paragraph(f"👔 Employees ({len(data['employees'])} total)", section_style))
            
            # Table headers
            employees_data = [['ID', 'Name', 'Position', 'Books Restocked']]
            
            # Table rows
            for employee in data['employees']:
                employees_data.append([
                    str(employee['id']),
                    employee['name'][:30],
                    employee['position'][:25],
                    str(employee['books_restocked'])
                ])
            
            employees_table = Table(employees_data, colWidths=[
                0.8*inch, 2.5*inch, 2.5*inch, 1.2*inch
            ])
            
            employees_table.setStyle(TableStyle([
                # Header row
                ('BACKGROUND', (0, 0), (-1, 0), green),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 9),
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
                ('TOPPADDING', (0, 0), (-1, 0), 10),
                
                # Data rows
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('ALIGN', (0, 1), (0, -1), 'CENTER'),  # ID centered
                ('ALIGN', (3, 1), (3, -1), 'CENTER'),  # Books restocked centered
                ('PADDING', (0, 1), (-1, -1), 6),
                
                # Grid
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('LINEBELOW', (0, 0), (-1, 0), 2, colors.Color(22/255, 163/255, 74/255)),
                
                # Alternating row colors
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.Color(0.95, 0.95, 0.95)]),
            ]))
            
            story.append(employees_table)
            
            # Employees summary
            total_restocked = sum(employee['books_restocked'] for employee in data['employees'])
            avg_restocked = total_restocked / len(data['employees']) if data['employees'] else 0
            
            summary_data = [[
                f"Total Books Restocked: {total_restocked:,}",
                f"Avg per Employee: {avg_restocked:.1f}",
                ""
            ]]
            summary_table = Table(summary_data, colWidths=[2.33*inch, 2.33*inch, 2.33*inch])
            summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), orange),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.white),
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('PADDING', (0, 0), (-1, -1), 10),
            ]))
            story.append(Spacer(1, 0.1*inch))
            story.append(summary_table)
        
        # Build PDF
        doc.build(story)
        buffer.seek(0)
        
        return send_file(
            buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'{filename}.pdf'
        )
    except Exception as e:
        print(f"Error generating PDF: {e}")
        return _generate_text_pdf_fallback(data, filename)

def _generate_text_pdf_fallback(data, filename):
    """Fallback text-based PDF if reportlab is not available"""
    text_content = f"""BOOKSTORE MANAGEMENT SYSTEM REPORT
{'='*60}

Report Type: {data['type'].title()}
Generated: {data['timestamp']}
Simulation Step: {data['simulation_step']}

"""
    
    if 'metrics' in data and data['metrics']:
        text_content += "METRICS\n" + "-"*60 + "\n"
        for key, value in data['metrics'].items():
            text_content += f"{key.replace('_', ' ').title()}: {value}\n"
        text_content += "\n"
    
    if data.get('books'):
        text_content += f"BOOKS: {len(data['books'])} titles\n"
        total_revenue = sum(book['revenue'] for book in data['books'])
        text_content += f"Total Book Revenue: ${total_revenue:.2f}\n\n"
    
    if data.get('customers'):
        text_content += f"CUSTOMERS: {len(data['customers'])} total\n"
        total_spent = sum(customer['total_spent'] for customer in data['customers'])
        text_content += f"Total Customer Spending: ${total_spent:.2f}\n"
    
    return send_file(
        io.BytesIO(text_content.encode('utf-8')),
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f'{filename}.pdf'
    )

def _generate_html_report(data, filename, report_type):
    """Generate comprehensive HTML format report with webapp color scheme"""
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Bookstore Report - {report_type.title()}</title>
    <style>
        :root {{
            --bg-primary: #0d0d0d;
            --bg-card: #1e1e1e;
            --accent-purple: #a855f7;
            --accent-orange: #fb923c;
            --accent-green: #4ade80;
            --text-primary: #f5f5f5;
            --text-muted: #737373;
        }}
        
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 40px;
            background: linear-gradient(135deg, #0d0d0d 0%, #1a1a1a 100%);
            color: var(--text-primary);
        }}
        
        .container {{
            max-width: 1400px;
            margin: 0 auto;
            background: var(--bg-card);
            padding: 40px;
            border-radius: 16px;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.5);
            border: 1px solid #333;
        }}
        
        h1 {{
            background: linear-gradient(135deg, var(--accent-purple), var(--accent-orange));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            font-size: 2.5rem;
            margin-bottom: 10px;
            text-align: center;
        }}
        
        h2 {{
            color: var(--accent-purple);
            border-bottom: 3px solid var(--accent-purple);
            padding-bottom: 10px;
            margin-top: 40px;
            font-size: 1.5rem;
        }}
        
        h2.purple {{ border-bottom-color: var(--accent-purple); }}
        h2.orange {{ color: var(--accent-orange); border-bottom-color: var(--accent-orange); }}
        h2.green {{ color: var(--accent-green); border-bottom-color: var(--accent-green); }}
        
        .metadata {{
            text-align: center;
            color: var(--text-muted);
            margin-bottom: 40px;
            padding: 20px;
            background: rgba(168, 85, 247, 0.1);
            border-radius: 12px;
            border: 1px solid rgba(168, 85, 247, 0.2);
        }}
        
        .metadata p {{
            margin: 5px 0;
            font-size: 0.95rem;
        }}
        
        /* Metrics Grid */
        .metrics-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin: 30px 0;
        }}
        
        .metric-card {{
            padding: 24px;
            border-radius: 12px;
            position: relative;
            overflow: hidden;
            color: white;
            text-align: center;
        }}
        
        .metric-card::before {{
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 4px;
        }}
        
        .metric-card.purple {{
            background: linear-gradient(135deg, var(--accent-purple), #7e22ce);
        }}
        
        .metric-card.orange {{
            background: linear-gradient(135deg, var(--accent-orange), #ea580c);
        }}
        
        .metric-card.green {{
            background: linear-gradient(135deg, var(--accent-green), #16a34a);
        }}
        
        .metric-label {{
            font-size: 0.875rem;
            text-transform: uppercase;
            letter-spacing: 1px;
            opacity: 0.9;
            margin-bottom: 8px;
        }}
        
        .metric-value {{
            font-size: 2rem;
            font-weight: 700;
            margin-top: 8px;
        }}
        
        /* Tables */
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
            font-size: 0.9rem;
        }}
        
        th {{
            color: white;
            padding: 14px 12px;
            text-align: left;
            font-weight: 600;
            text-transform: uppercase;
            font-size: 0.85rem;
            letter-spacing: 0.5px;
        }}
        
        table.purple th {{ background: var(--accent-purple); }}
        table.orange th {{ background: var(--accent-orange); }}
        table.green th {{ background: var(--accent-green); }}
        
        td {{
            padding: 12px;
            border-bottom: 1px solid #333;
            color: var(--text-primary);
        }}
        
        tr:hover td {{
            background: rgba(168, 85, 247, 0.1);
        }}
        
        tbody tr:nth-child(even) {{
            background: rgba(255, 255, 255, 0.02);
        }}
        
        /* Summary Boxes */
        .summary-box {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin: 20px 0;
        }}
        
        .summary-item {{
            padding: 16px;
            border-radius: 8px;
            text-align: center;
            color: white;
            font-weight: 600;
        }}
        
        .summary-item.purple {{ background: linear-gradient(135deg, var(--accent-purple), #7e22ce); }}
        .summary-item.orange {{ background: linear-gradient(135deg, var(--accent-orange), #ea580c); }}
        .summary-item.green {{ background: linear-gradient(135deg, var(--accent-green), #16a34a); }}
        
        @media print {{
            body {{ background: white; padding: 0; }}
            .container {{ box-shadow: none; }}
        }}
        
        @media (max-width: 768px) {{
            .container {{ padding: 20px; }}
            table {{ font-size: 0.8rem; }}
            th, td {{ padding: 8px; }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 Bookstore Management System Report</h1>
        <div class="metadata">
            <p><strong>Report Type:</strong> {report_type.title()}</p>
            <p><strong>Generated:</strong> {data['timestamp'][:19]}</p>
            <p><strong>Simulation Step:</strong> {data['simulation_step']}</p>
        </div>
"""
    
    # Add metrics
    if 'metrics' in data and data['metrics']:
        html_content += """
        <h2 class="purple">📈 Performance Metrics</h2>
        <div class="metrics-grid">
"""
        colors = ['purple', 'orange', 'green']
        for idx, (key, value) in enumerate(data['metrics'].items()):
            color = colors[idx % 3]
            formatted_value = f"${value:,.2f}" if 'revenue' in key.lower() else f"{value:,}"
            html_content += f"""
            <div class="metric-card {color}">
                <div class="metric-label">{key.replace('_', ' ').title()}</div>
                <div class="metric-value">{formatted_value}</div>
            </div>
"""
        html_content += """
        </div>
"""
    
    # Add books table
    if data.get('books'):
        total_stock = sum(book['stock'] for book in data['books'])
        total_sales = sum(book['sales'] for book in data['books'])
        total_revenue = sum(book['revenue'] for book in data['books'])
        
        html_content += f"""
        <h2 class="purple">📚 Books Inventory ({len(data['books'])} titles)</h2>
        <table class="purple">
            <thead>
                <tr>
                    <th>ISBN</th>
                    <th>Title</th>
                    <th>Author</th>
                    <th>Genre</th>
                    <th style="text-align: right;">Price</th>
                    <th style="text-align: center;">Stock</th>
                    <th style="text-align: center;">Sales</th>
                    <th style="text-align: right;">Revenue</th>
                </tr>
            </thead>
            <tbody>
"""
        for book in data['books']:
            html_content += f"""
                <tr>
                    <td>{book['isbn']}</td>
                    <td>{book['title']}</td>
                    <td>{book['author']}</td>
                    <td>{book['genre']}</td>
                    <td style="text-align: right;">${book['price']:.2f}</td>
                    <td style="text-align: center;">{book['stock']}</td>
                    <td style="text-align: center;">{book['sales']}</td>
                    <td style="text-align: right;">${book['revenue']:.2f}</td>
                </tr>
"""
        html_content += f"""
            </tbody>
        </table>
        <div class="summary-box">
            <div class="summary-item green">Total Stock: {total_stock:,}</div>
            <div class="summary-item green">Total Sales: {total_sales:,}</div>
            <div class="summary-item green">Total Revenue: ${total_revenue:,.2f}</div>
        </div>
"""
    
    # Add customers table
    if data.get('customers'):
        total_orders = sum(customer['orders'] for customer in data['customers'])
        total_spent = sum(customer['total_spent'] for customer in data['customers'])
        avg_spent = total_spent / len(data['customers']) if data['customers'] else 0
        
        html_content += f"""
        <h2 class="orange">👥 Customers ({len(data['customers'])} total)</h2>
        <table class="orange">
            <thead>
                <tr>
                    <th style="text-align: center;">ID</th>
                    <th>Name</th>
                    <th>Email</th>
                    <th style="text-align: center;">Loyalty Points</th>
                    <th style="text-align: center;">Orders</th>
                    <th style="text-align: right;">Total Spent</th>
                </tr>
            </thead>
            <tbody>
"""
        for customer in data['customers']:
            html_content += f"""
                <tr>
                    <td style="text-align: center;">{customer['id']}</td>
                    <td>{customer['name']}</td>
                    <td>{customer['email']}</td>
                    <td style="text-align: center;">{customer['loyalty_points']}</td>
                    <td style="text-align: center;">{customer['orders']}</td>
                    <td style="text-align: right;">${customer['total_spent']:.2f}</td>
                </tr>
"""
        html_content += f"""
            </tbody>
        </table>
        <div class="summary-box">
            <div class="summary-item purple">Total Orders: {total_orders:,}</div>
            <div class="summary-item purple">Total Spent: ${total_spent:,.2f}</div>
            <div class="summary-item purple">Avg per Customer: ${avg_spent:.2f}</div>
        </div>
"""
    
    # Add employees table
    if data.get('employees'):
        total_restocked = sum(employee['books_restocked'] for employee in data['employees'])
        avg_restocked = total_restocked / len(data['employees']) if data['employees'] else 0
        
        html_content += f"""
        <h2 class="green">👔 Employees ({len(data['employees'])} total)</h2>
        <table class="green">
            <thead>
                <tr>
                    <th style="text-align: center;">ID</th>
                    <th>Name</th>
                    <th>Position</th>
                    <th style="text-align: center;">Books Restocked</th>
                </tr>
            </thead>
            <tbody>
"""
        for employee in data['employees']:
            html_content += f"""
                <tr>
                    <td style="text-align: center;">{employee['id']}</td>
                    <td>{employee['name']}</td>
                    <td>{employee['position']}</td>
                    <td style="text-align: center;">{employee['books_restocked']}</td>
                </tr>
"""
        html_content += f"""
            </tbody>
        </table>
        <div class="summary-box">
            <div class="summary-item orange">Total Books Restocked: {total_restocked:,}</div>
            <div class="summary-item orange">Avg per Employee: {avg_restocked:.1f}</div>
            <div class="summary-item orange">Active Staff: {len(data['employees'])}</div>
        </div>
"""
    
    html_content += """
    </div>
</body>
</html>
"""
    
    return send_file(
        io.BytesIO(html_content.encode('utf-8')),
        mimetype='text/html',
        as_attachment=True,
        download_name=f'{filename}.html'
    )

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🏪 BOOKSTORE MANAGEMENT SYSTEM - WEB INTERFACE")
    print("="*60)
    
    # Initialize simulation on startup
    print("\n🔄 Initializing simulation...")
    try:
        simulation = BookstoreModel(
            num_customers=simulation_config['num_customers'],
            num_employees=simulation_config['num_employees'],
            num_books=simulation_config['num_books'],
            initial_budget=simulation_config['initial_budget'],
            use_sample_data=True,
            verbose=False
        )
        print("✅ Simulation initialized successfully")
        print(f"   - Customers: {simulation_config['num_customers']}")
        print(f"   - Employees: {simulation_config['num_employees']}")
        print(f"   - Books: {simulation_config['num_books']}")
        
        # Check ontology
        onto = simulation.get_ontology()
        if onto:
            num_classes = len(list(onto.classes())) - 1  # Exclude Thing
            num_individuals = len(list(onto.individuals()))
            print(f"   - Ontology Classes: {num_classes}")
            print(f"   - Ontology Individuals: {num_individuals}")
    except Exception as e:
        print(f"⚠️  Warning: Could not initialize simulation: {e}")
    
    print(f"\n🌐 Web Interface: http://localhost:5000")
    print(f"📊 Dashboard: http://localhost:5000/")
    print(f"👥 Agents: http://localhost:5000/agents")
    print(f"📚 Inventory: http://localhost:5000/inventory")
    print(f"⚙️  Simulation: http://localhost:5000/simulation")
    print(f"🔷 Ontology: http://localhost:5000/ontology")
    print(f"📈 Reports: http://localhost:5000/reports")
    print("\n" + "="*60 + "\n")
    
    # Open browser after a short delay
    def open_browser():
        webbrowser.open('http://localhost:5000')
    
    # Start browser in a separate thread after 1.5 seconds
    timer = threading.Timer(1.5, open_browser)
    timer.daemon = True
    timer.start()
    
    # Start Flask app
    app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)
