"""
Ontology Utilities Module
Provides helper functions for ontology management, validation, and analysis.
"""

from typing import List, Dict, Any, Optional, Set, Tuple
from owlready2 import *
import json
from datetime import datetime


class OntologyValidator:
    """Validates ontology structure and consistency."""
    
    def __init__(self, ontology):
        """
        Initialize validator with an ontology.
        
        Args:
            ontology: Owlready2 ontology instance
        """
        self.onto = ontology
        self.validation_results = {}
    
    def validate_all(self) -> Dict[str, Any]:
        """
        Run all validation checks.
        
        Returns:
            Dictionary with validation results
        """
        results = {
            'timestamp': datetime.now().isoformat(),
            'consistency': self.check_consistency(),
            'completeness': self.check_completeness(),
            'redundancy': self.check_redundancy(),
            'domain_range': self.check_domain_range(),
            'orphans': self.find_orphan_classes(),
            'summary': {}
        }
        
        # Calculate summary
        total_checks = 5
        passed_checks = sum([
            results['consistency']['is_consistent'],
            results['completeness']['is_complete'],
            not results['redundancy']['has_redundancy'],
            results['domain_range']['is_valid'],
            len(results['orphans']) == 0
        ])
        
        results['summary'] = {
            'total_checks': total_checks,
            'passed': passed_checks,
            'failed': total_checks - passed_checks,
            'score': (passed_checks / total_checks) * 100
        }
        
        self.validation_results = results
        return results
    
    def check_consistency(self) -> Dict[str, Any]:
        """
        Check ontology consistency using a reasoner.
        
        Returns:
            Dictionary with consistency check results
        """
        try:
            with self.onto:
                sync_reasoner_pellet(infer_property_values=True)
            return {
                'is_consistent': True,
                'message': 'Ontology is consistent',
                'issues': []
            }
        except Exception as e:
            return {
                'is_consistent': False,
                'message': 'Ontology has consistency issues',
                'issues': [str(e)]
            }
    
    def check_completeness(self) -> Dict[str, Any]:
        """
        Check if ontology has all required elements.
        
        Returns:
            Dictionary with completeness check results
        """
        issues = []
        
        # Check for classes
        classes = list(self.onto.classes())
        if len(classes) == 0:
            issues.append("No classes defined")
        
        # Check for properties
        obj_props = list(self.onto.object_properties())
        data_props = list(self.onto.data_properties())
        if len(obj_props) == 0 and len(data_props) == 0:
            issues.append("No properties defined")
        
        # Check for individuals
        individuals = list(self.onto.individuals())
        if len(individuals) == 0:
            issues.append("No individuals defined")
        
        # Check if classes have properties
        classes_without_props = []
        for cls in classes:
            if cls.name == 'Thing':
                continue
            has_props = False
            for prop in obj_props + data_props:
                if hasattr(prop, 'domain') and cls in prop.domain:
                    has_props = True
                    break
            if not has_props:
                classes_without_props.append(cls.name)
        
        if classes_without_props:
            issues.append(f"Classes without properties: {', '.join(classes_without_props)}")
        
        return {
            'is_complete': len(issues) == 0,
            'message': 'Ontology is complete' if len(issues) == 0 else 'Ontology has missing elements',
            'issues': issues,
            'stats': {
                'classes': len(classes),
                'object_properties': len(obj_props),
                'data_properties': len(data_props),
                'individuals': len(individuals)
            }
        }
    
    def check_redundancy(self) -> Dict[str, Any]:
        """
        Check for redundant or duplicate elements.
        
        Returns:
            Dictionary with redundancy check results
        """
        issues = []
        
        # Check for duplicate class names (case-insensitive)
        class_names = [cls.name.lower() for cls in self.onto.classes()]
        duplicates = [name for name in class_names if class_names.count(name) > 1]
        if duplicates:
            issues.append(f"Duplicate class names: {set(duplicates)}")
        
        # Check for duplicate property names
        prop_names = []
        for prop in list(self.onto.object_properties()) + list(self.onto.data_properties()):
            prop_names.append(prop.name.lower())
        
        prop_duplicates = [name for name in prop_names if prop_names.count(name) > 1]
        if prop_duplicates:
            issues.append(f"Duplicate property names: {set(prop_duplicates)}")
        
        return {
            'has_redundancy': len(issues) > 0,
            'message': 'No redundancy found' if len(issues) == 0 else 'Redundancy detected',
            'issues': issues
        }
    
    def check_domain_range(self) -> Dict[str, Any]:
        """
        Validate domain and range constraints for properties.
        
        Returns:
            Dictionary with domain/range validation results
        """
        issues = []
        
        # Check object properties
        for prop in self.onto.object_properties():
            if not hasattr(prop, 'domain') or not prop.domain:
                issues.append(f"Object property '{prop.name}' has no domain")
            if not hasattr(prop, 'range') or not prop.range:
                issues.append(f"Object property '{prop.name}' has no range")
        
        # Check data properties
        for prop in self.onto.data_properties():
            if not hasattr(prop, 'domain') or not prop.domain:
                issues.append(f"Data property '{prop.name}' has no domain")
            if not hasattr(prop, 'range') or not prop.range:
                issues.append(f"Data property '{prop.name}' has no range")
        
        return {
            'is_valid': len(issues) == 0,
            'message': 'All properties have valid domain/range' if len(issues) == 0 else 'Some properties lack domain/range',
            'issues': issues
        }
    
    def find_orphan_classes(self) -> List[str]:
        """
        Find classes that have no instances and no subclasses.
        
        Returns:
            List of orphan class names
        """
        orphans = []
        
        for cls in self.onto.classes():
            if cls.name == 'Thing':
                continue
            
            # Check for instances
            has_instances = len(list(cls.instances())) > 0
            
            # Check for subclasses
            has_subclasses = len(list(cls.subclasses())) > 1  # >1 because class is subclass of itself
            
            if not has_instances and not has_subclasses:
                orphans.append(cls.name)
        
        return orphans


class OntologyAnalyzer:
    """Analyzes ontology structure and provides insights."""
    
    def __init__(self, ontology):
        """
        Initialize analyzer with an ontology.
        
        Args:
            ontology: Owlready2 ontology instance
        """
        self.onto = ontology
    
    def get_class_hierarchy(self) -> Dict[str, Any]:
        """
        Build a hierarchical structure of all classes.
        
        Returns:
            Dictionary representing class hierarchy
        """
        def build_tree(cls):
            children = []
            for subclass in cls.subclasses():
                if subclass != cls:  # Avoid self-reference
                    children.append(build_tree(subclass))
            
            return {
                'name': cls.name,
                'instances': len(list(cls.instances())),
                'children': children
            }
        
        return build_tree(self.onto.Thing)
    
    def get_property_usage(self) -> Dict[str, Any]:
        """
        Analyze how properties are used across individuals.
        
        Returns:
            Dictionary with property usage statistics
        """
        usage = {
            'object_properties': {},
            'data_properties': {}
        }
        
        # Analyze object properties
        for prop in self.onto.object_properties():
            count = 0
            for individual in self.onto.individuals():
                if hasattr(individual, prop.name):
                    prop_value = getattr(individual, prop.name)
                    if prop_value:
                        count += 1 if not isinstance(prop_value, list) else len(prop_value)
            
            usage['object_properties'][prop.name] = {
                'usage_count': count,
                'domain': [d.name for d in prop.domain] if hasattr(prop, 'domain') else [],
                'range': [r.name for r in prop.range] if hasattr(prop, 'range') else []
            }
        
        # Analyze data properties
        for prop in self.onto.data_properties():
            count = 0
            for individual in self.onto.individuals():
                if hasattr(individual, prop.name):
                    prop_value = getattr(individual, prop.name)
                    if prop_value is not None:
                        count += 1
            
            usage['data_properties'][prop.name] = {
                'usage_count': count,
                'domain': [d.name for d in prop.domain] if hasattr(prop, 'domain') else [],
                'range': str(prop.range[0]) if hasattr(prop, 'range') and prop.range else 'unknown'
            }
        
        return usage
    
    def get_class_statistics(self) -> List[Dict[str, Any]]:
        """
        Get statistics for each class.
        
        Returns:
            List of dictionaries with class statistics
        """
        stats = []
        
        for cls in self.onto.classes():
            if cls.name == 'Thing':
                continue
            
            instances = list(cls.instances())
            
            # Count properties used by instances
            properties_used = set()
            for instance in instances:
                for prop in self.onto.object_properties():
                    if hasattr(instance, prop.name) and getattr(instance, prop.name):
                        properties_used.add(prop.name)
                for prop in self.onto.data_properties():
                    if hasattr(instance, prop.name) and getattr(instance, prop.name) is not None:
                        properties_used.add(prop.name)
            
            stats.append({
                'class_name': cls.name,
                'instance_count': len(instances),
                'properties_used': len(properties_used),
                'parent': cls.is_a[0].name if cls.is_a else 'Thing'
            })
        
        return stats
    
    def find_most_connected_classes(self, top_n: int = 5) -> List[Dict[str, Any]]:
        """
        Find classes with most property connections.
        
        Args:
            top_n (int): Number of top classes to return
            
        Returns:
            List of most connected classes
        """
        connections = {}
        
        for cls in self.onto.classes():
            if cls.name == 'Thing':
                continue
            
            conn_count = 0
            
            # Count as domain
            for prop in self.onto.object_properties():
                if hasattr(prop, 'domain') and cls in prop.domain:
                    conn_count += 1
            
            for prop in self.onto.data_properties():
                if hasattr(prop, 'domain') and cls in prop.domain:
                    conn_count += 1
            
            # Count as range
            for prop in self.onto.object_properties():
                if hasattr(prop, 'range') and cls in prop.range:
                    conn_count += 1
            
            connections[cls.name] = conn_count
        
        # Sort by connection count
        sorted_classes = sorted(connections.items(), key=lambda x: x[1], reverse=True)
        
        return [{'class': name, 'connections': count} for name, count in sorted_classes[:top_n]]


class OntologyExporter:
    """Export ontology in various formats."""
    
    def __init__(self, ontology):
        """
        Initialize exporter with an ontology.
        
        Args:
            ontology: Owlready2 ontology instance
        """
        self.onto = ontology
    
    def export_to_json(self) -> str:
        """
        Export ontology structure to JSON.
        
        Returns:
            JSON string representation
        """
        data = {
            'metadata': {
                'name': self.onto.name,
                'base_iri': self.onto.base_iri,
                'exported_at': datetime.now().isoformat()
            },
            'classes': [],
            'object_properties': [],
            'data_properties': [],
            'individuals': []
        }
        
        # Export classes
        for cls in self.onto.classes():
            if cls.name == 'Thing':
                continue
            
            data['classes'].append({
                'name': cls.name,
                'parent': cls.is_a[0].name if cls.is_a else 'Thing',
                'comment': cls.comment[0] if cls.comment else None
            })
        
        # Export object properties
        for prop in self.onto.object_properties():
            data['object_properties'].append({
                'name': prop.name,
                'domain': [d.name for d in prop.domain] if hasattr(prop, 'domain') else [],
                'range': [r.name for r in prop.range] if hasattr(prop, 'range') else [],
                'comment': prop.comment[0] if prop.comment else None
            })
        
        # Export data properties
        for prop in self.onto.data_properties():
            data['data_properties'].append({
                'name': prop.name,
                'domain': [d.name for d in prop.domain] if hasattr(prop, 'domain') else [],
                'range': str(prop.range[0]) if hasattr(prop, 'range') and prop.range else None,
                'comment': prop.comment[0] if prop.comment else None
            })
        
        # Export individuals
        for ind in self.onto.individuals():
            props = {}
            for prop in self.onto.object_properties():
                if hasattr(ind, prop.name):
                    value = getattr(ind, prop.name)
                    if value:
                        props[prop.name] = [v.name for v in value] if isinstance(value, list) else value.name
            
            for prop in self.onto.data_properties():
                if hasattr(ind, prop.name):
                    value = getattr(ind, prop.name)
                    if value is not None:
                        props[prop.name] = value
            
            data['individuals'].append({
                'name': ind.name,
                'class': ind.is_a[0].name if ind.is_a else 'Thing',
                'properties': props
            })
        
        return json.dumps(data, indent=2)
    
    def export_to_csv_summary(self) -> str:
        """
        Export ontology summary to CSV format.
        
        Returns:
            CSV string with ontology summary
        """
        lines = []
        lines.append("Type,Name,Count")
        
        # Classes
        for cls in self.onto.classes():
            if cls.name == 'Thing':
                continue
            instance_count = len(list(cls.instances()))
            lines.append(f"Class,{cls.name},{instance_count}")
        
        # Properties
        obj_prop_count = len(list(self.onto.object_properties()))
        data_prop_count = len(list(self.onto.data_properties()))
        lines.append(f"Object Properties,Total,{obj_prop_count}")
        lines.append(f"Data Properties,Total,{data_prop_count}")
        
        # Individuals
        total_individuals = len(list(self.onto.individuals()))
        lines.append(f"Individuals,Total,{total_individuals}")
        
        return "\n".join(lines)
    
    def export_to_markdown(self) -> str:
        """
        Export ontology documentation to Markdown.
        
        Returns:
            Markdown formatted documentation
        """
        lines = []
        lines.append(f"# {self.onto.name} Ontology Documentation")
        lines.append(f"\n**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"\n**Base IRI:** {self.onto.base_iri}")
        
        # Classes section
        lines.append("\n## Classes\n")
        for cls in self.onto.classes():
            if cls.name == 'Thing':
                continue
            
            lines.append(f"### {cls.name}")
            if cls.comment:
                lines.append(f"\n{cls.comment[0]}")
            
            parent = cls.is_a[0].name if cls.is_a else 'Thing'
            lines.append(f"\n- **Parent:** {parent}")
            
            instance_count = len(list(cls.instances()))
            lines.append(f"- **Instances:** {instance_count}\n")
        
        # Object Properties section
        lines.append("\n## Object Properties\n")
        for prop in self.onto.object_properties():
            lines.append(f"### {prop.name}")
            if prop.comment:
                lines.append(f"\n{prop.comment[0]}")
            
            domain = [d.name for d in prop.domain] if hasattr(prop, 'domain') else []
            range_val = [r.name for r in prop.range] if hasattr(prop, 'range') else []
            
            lines.append(f"\n- **Domain:** {', '.join(domain)}")
            lines.append(f"- **Range:** {', '.join(range_val)}\n")
        
        # Data Properties section
        lines.append("\n## Data Properties\n")
        for prop in self.onto.data_properties():
            lines.append(f"### {prop.name}")
            if prop.comment:
                lines.append(f"\n{prop.comment[0]}")
            
            domain = [d.name for d in prop.domain] if hasattr(prop, 'domain') else []
            range_val = str(prop.range[0]) if hasattr(prop, 'range') and prop.range else 'unknown'
            
            lines.append(f"\n- **Domain:** {', '.join(domain)}")
            lines.append(f"- **Range:** {range_val}\n")
        
        return "\n".join(lines)


def quick_stats(ontology) -> Dict[str, int]:
    """
    Get quick statistics about an ontology.
    
    Args:
        ontology: Owlready2 ontology instance
        
    Returns:
        Dictionary with basic statistics
    """
    return {
        'classes': len(list(ontology.classes())) - 1,  # Exclude Thing
        'object_properties': len(list(ontology.object_properties())),
        'data_properties': len(list(ontology.data_properties())),
        'individuals': len(list(ontology.individuals())),
        'axioms': len(list(ontology.axioms()))
    }


def find_class_by_name(ontology, class_name: str):
    """
    Find a class by name (case-insensitive).
    
    Args:
        ontology: Owlready2 ontology instance
        class_name (str): Name of the class to find
        
    Returns:
        Class object or None
    """
    for cls in ontology.classes():
        if cls.name.lower() == class_name.lower():
            return cls
    return None


def find_property_by_name(ontology, prop_name: str):
    """
    Find a property by name (case-insensitive).
    
    Args:
        ontology: Owlready2 ontology instance
        prop_name (str): Name of the property to find
        
    Returns:
        Property object or None
    """
    # Check object properties
    for prop in ontology.object_properties():
        if prop.name.lower() == prop_name.lower():
            return prop
    
    # Check data properties
    for prop in ontology.data_properties():
        if prop.name.lower() == prop_name.lower():
            return prop
    
    return None


def get_all_subclasses(cls, include_self: bool = False) -> Set:
    """
    Get all subclasses of a class recursively.
    
    Args:
        cls: Class object
        include_self (bool): Whether to include the class itself
        
    Returns:
        Set of all subclasses
    """
    subclasses = set()
    if include_self:
        subclasses.add(cls)
    
    for subclass in cls.subclasses():
        if subclass != cls:
            subclasses.add(subclass)
            subclasses.update(get_all_subclasses(subclass, include_self=False))
    
    return subclasses


def get_class_depth(cls) -> int:
    """
    Calculate the depth of a class in the hierarchy.
    
    Args:
        cls: Class object
        
    Returns:
        Integer depth (Thing = 0, direct subclasses = 1, etc.)
    """
    depth = 0
    current = cls
    
    while current.is_a and current.is_a[0].name != 'Thing':
        depth += 1
        current = current.is_a[0]
    
    return depth
