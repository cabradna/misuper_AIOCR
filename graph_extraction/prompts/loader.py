"""
YAML prompt loader with $placeholder substitution.

Loads prompt templates from YAML files and substitutes placeholders
with provided values.
"""

import re
from pathlib import Path
from typing import Any

import yaml


# Directory containing YAML prompt templates
PROMPTS_DIR = Path(__file__).parent


def substitute_placeholders(template: str, values: dict[str, Any]) -> str:
    """Substitute $placeholder tokens with values from dict.

    Args:
        template: String containing $placeholder tokens
        values: Dict mapping placeholder names to values

    Returns:
        String with placeholders replaced by values

    Example:
        >>> substitute_placeholders("Hello $name!", {"name": "World"})
        "Hello World!"
    """
    result = template

    for key, value in values.items():
        # Handle both $key and ${key} syntax
        pattern = rf'\$\{{{key}\}}|\${key}(?![a-zA-Z0-9_])'
        result = re.sub(pattern, str(value) if value is not None else "", result)

    return result


def load_yaml_prompt(
    filename: str,
    values: dict[str, Any] | None = None,
    prompts_dir: Path | None = None
) -> str:
    """Load a YAML prompt template and substitute placeholders.

    Args:
        filename: Name of the YAML file (e.g., "bulk_extraction.yaml")
        values: Dict of placeholder values to substitute
        prompts_dir: Optional override for prompts directory

    Returns:
        Formatted prompt string with placeholders substituted

    Raises:
        FileNotFoundError: If YAML file doesn't exist
        KeyError: If required placeholder is missing from values
    """
    directory = prompts_dir or PROMPTS_DIR
    yaml_path = directory / filename

    if not yaml_path.exists():
        raise FileNotFoundError(f"Prompt template not found: {yaml_path}")

    with open(yaml_path, "r", encoding="utf-8") as f:
        prompt_data = yaml.safe_load(f)

    # Extract the prompt text from YAML structure
    # Support both flat string and structured format
    if isinstance(prompt_data, str):
        template = prompt_data
    elif isinstance(prompt_data, dict):
        # Look for common keys: "prompt", "user", "template", "content"
        for key in ["prompt", "user", "template", "content"]:
            if key in prompt_data:
                template = prompt_data[key]
                break
        else:
            # If none found, convert entire dict to string
            template = yaml.dump(prompt_data, allow_unicode=True)
    else:
        template = str(prompt_data)

    # Substitute placeholders if values provided
    if values:
        template = substitute_placeholders(template, values)

    return template


def format_fields_from_schema(schema: dict) -> str:
    """Format field descriptions from JSON Schema for prompt inclusion.

    Args:
        schema: JSON Schema dict with "properties" containing field definitions

    Returns:
        Formatted string with one field per line
    """
    lines = []
    properties = schema.get("properties", {})

    for field_name, field_def in properties.items():
        desc = field_def.get("description", "")
        field_type = field_def.get("type", "string")
        lines.append(f"- {field_name} ({field_type}): {desc}")

    return "\n".join(lines)
