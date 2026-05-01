from typing import Dict
from collections import defaultdict

# Aggregation Store (time-series counts per component)
aggregation: Dict[str, int] = defaultdict(int)

def increment_aggregation(component_id: str):
    aggregation[component_id] += 1

def get_aggregation() -> Dict[str, int]:
    return dict(aggregation)

def reset_aggregation():
    aggregation.clear()