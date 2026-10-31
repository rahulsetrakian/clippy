from typing import Callable, Dict, Any, List
from pydantic import BaseModel

class ToolDefinition(BaseModel):
    name: str
    description: str
    parameters: dict
    func: Callable

class ToolRegistry:
    def __init__(self):
        self._tools: Dict[str, ToolDefinition] = {}

    def register(self, name: str, description: str, parameters: dict):
        def decorator(func: Callable):
            self._tools[name] = ToolDefinition(
                name=name,
                description=description,
                parameters=parameters,
                func=func
            )
            return func
        return decorator

    def get_tool(self, name: str) -> ToolDefinition:
        return self._tools.get(name)

    def get_all_tools(self) -> List[ToolDefinition]:
        return list(self._tools.values())
    
    def get_definitions_for_llm(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.parameters
                }
            }
            for tool in self._tools.values()
        ]

registry = ToolRegistry()
