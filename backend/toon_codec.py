"""TOON (Token Oriented Object Notation) Codec

Implements bidirectional conversion between TOON and JSON/YAML formats.
Follows the official TOON specification v2.0.

TOON Reference: https://github.com/toon-format/spec
"""

import json
import yaml
import re
from typing import Any, Dict, List, Union, Tuple


class TOONEncoder:
    """Encodes Python objects to TOON format following spec v2.0"""
    
    def __init__(self, delimiter: str = ',', indent_size: int = 2):
        self.delimiter = delimiter
        self.indent_size = indent_size
    
    def encode(self, obj: Any) -> str:
        """Convert Python object to TOON string"""
        return self._encode_value(obj, 0).rstrip()
    
    def _encode_value(self, value: Any, depth: int) -> str:
        """Encode a value at given depth"""
        if value is None:
            return 'null'
        elif isinstance(value, bool):
            return 'true' if value else 'false'
        elif isinstance(value, (int, float)):
            return self._encode_number(value)
        elif isinstance(value, str):
            return self._encode_string(value, in_array=False)
        elif isinstance(value, list):
            return self._encode_array(value, depth, key=None)
        elif isinstance(value, dict):
            return self._encode_object(value, depth)
        else:
            return 'null'
    
    def _encode_number(self, num: Union[int, float]) -> str:
        """Encode number in canonical form (no scientific notation)"""
        if num == 0 or num == -0:
            return '0'
        if not isinstance(num, (int, float)) or not (-float('inf') < num < float('inf')):
            return 'null'
        
        # Convert to string without scientific notation
        s = f"{num:.15f}" if isinstance(num, float) else str(num)
        
        # Remove trailing zeros after decimal point
        if '.' in s:
            s = s.rstrip('0').rstrip('.')
        
        return s
    
    def _encode_string(self, s: str, in_array: bool = False) -> str:
        """Encode string with quoting rules from spec"""
        # Check if quoting is required
        needs_quotes = (
            s == '' or
            s != s.strip() or  # Leading/trailing whitespace
            s in ('true', 'false', 'null') or
            self._is_numeric_like(s) or
            ':' in s or
            '"' in s or
            '\\' in s or
            '\n' in s or
            '\r' in s or
            '\t' in s or
            '[' in s or ']' in s or
            '{' in s or '}' in s or
            (in_array and self.delimiter in s) or
            s.startswith('-')
        )
        
        if needs_quotes:
            # Escape special characters
            escaped = s.replace('\\', '\\\\').replace('"', '\\"')
            escaped = escaped.replace('\n', '\\n').replace('\r', '\\r').replace('\t', '\\t')
            return f'"{escaped}"'
        
        return s
    
    def _is_numeric_like(self, s: str) -> bool:
        """Check if string looks like a number"""
        try:
            float(s)
            return True
        except ValueError:
            return False
    
    def _encode_key(self, key: str) -> str:
        """Encode object key following spec rules"""
        # Unquoted keys must match: ^[A-Za-z_][A-Za-z0-9_.]*$
        if re.match(r'^[A-Za-z_][A-Za-z0-9_.]*$', key):
            return key
        else:
            # Quote and escape
            escaped = key.replace('\\', '\\\\').replace('"', '\\"')
            escaped = escaped.replace('\n', '\\n').replace('\r', '\\r').replace('\t', '\\t')
            return f'"{escaped}"'
    
    def _encode_object(self, obj: Dict, depth: int) -> str:
        """Encode object using indentation for hierarchy"""
        if not obj:
            return ''
        
        lines = []
        indent = ' ' * (depth * self.indent_size)
        
        for key, value in obj.items():
            encoded_key = self._encode_key(key)
            
            if isinstance(value, dict):
                # Nested object: key: alone, then nested content at depth+1
                lines.append(f"{indent}{encoded_key}:")
                nested_content = self._encode_object(value, depth + 1)
                if nested_content:
                    lines.append(nested_content)
            elif isinstance(value, list):
                # Array with key prefix
                array_content = self._encode_array(value, depth, key=encoded_key)
                lines.append(array_content)
            else:
                # Primitive: key: value
                encoded_value = self._encode_value(value, depth)
                lines.append(f"{indent}{encoded_key}: {encoded_value}")
        
        return '\n'.join(lines)
    
    def _encode_array(self, arr: List, depth: int, key: str = None) -> str:
        """Encode array following spec rules"""
        indent = ' ' * (depth * self.indent_size)
        
        if not arr:
            # Empty array
            header = f"{key}[0]:" if key else "[0]:"
            return f"{indent}{header}"
        
        # Check if this is a uniform array of objects (tabular format)
        if self._is_tabular(arr):
            return self._encode_tabular_array(arr, depth, key)
        
        # Check if all elements are primitives (inline format)
        if all(not isinstance(item, (dict, list)) for item in arr):
            return self._encode_inline_array(arr, depth, key)
        
        # Mixed/non-uniform array (expanded list format)
        return self._encode_list_array(arr, depth, key)
    
    def _is_tabular(self, arr: List) -> bool:
        """Check if array qualifies for tabular format"""
        if not arr or not isinstance(arr[0], dict):
            return False
        
        # All elements must be dicts with same keys and all values must be primitives
        first_keys = set(arr[0].keys())
        for item in arr:
            if not isinstance(item, dict):
                return False
            if set(item.keys()) != first_keys:
                return False
            # Check all values are primitives
            for val in item.values():
                if isinstance(val, (dict, list)):
                    return False
        
        return True
    
    def _encode_inline_array(self, arr: List, depth: int, key: str = None) -> str:
        """Encode primitive array as inline values"""
        indent = ' ' * (depth * self.indent_size)
        values = [self._encode_string(str(v) if not isinstance(v, str) else v, in_array=True) 
                  if isinstance(v, str) else self._encode_value(v, depth)
                  for v in arr]
        
        header = f"{key}[{len(arr)}]" if key else f"[{len(arr)}]"
        return f"{indent}{header}: {self.delimiter.join(values)}"
    
    def _encode_tabular_array(self, arr: List[Dict], depth: int, key: str = None) -> str:
        """Encode uniform array in tabular format"""
        indent = ' ' * (depth * self.indent_size)
        row_indent = ' ' * ((depth + 1) * self.indent_size)
        
        # Get field names from first object
        fields = list(arr[0].keys())
        encoded_fields = [self._encode_key(f) for f in fields]
        
        # Build header: key[N]{field1,field2,...}:
        header = f"{key}[{len(arr)}]" if key else f"[{len(arr)}]"
        header += f"{{{self.delimiter.join(encoded_fields)}}}:"
        
        lines = [f"{indent}{header}"]
        
        # Add rows
        for item in arr:
            row_values = []
            for field in fields:
                val = item[field]
                if isinstance(val, str):
                    row_values.append(self._encode_string(val, in_array=True))
                else:
                    row_values.append(self._encode_value(val, depth + 1))
            lines.append(f"{row_indent}{self.delimiter.join(row_values)}")
        
        return '\n'.join(lines)
    
    def _encode_list_array(self, arr: List, depth: int, key: str = None) -> str:
        """Encode mixed/non-uniform array as expanded list"""
        indent = ' ' * (depth * self.indent_size)
        item_indent = ' ' * ((depth + 1) * self.indent_size)
        
        # Header
        header = f"{key}[{len(arr)}]" if key else f"[{len(arr)}]"
        lines = [f"{indent}{header}:"]
        
        # List items
        for item in arr:
            if isinstance(item, dict):
                # Object as list item
                if not item:
                    lines.append(f"{item_indent}-")
                else:
                    # First field on hyphen line
                    first_key = list(item.keys())[0]
                    first_val = item[first_key]
                    encoded_key = self._encode_key(first_key)
                    
                    if isinstance(first_val, list):
                        # Array as first field
                        array_content = self._encode_array(first_val, depth + 1, key=encoded_key)
                        # Remove leading indent from array content
                        array_content = array_content[len(item_indent):]
                        lines.append(f"{item_indent}- {array_content}")
                    elif isinstance(first_val, dict):
                        # Nested object as first field
                        lines.append(f"{item_indent}- {encoded_key}:")
                        nested_content = self._encode_object(first_val, depth + 2)
                        if nested_content:
                            lines.append(nested_content)
                    else:
                        # Primitive as first field
                        encoded_val = self._encode_value(first_val, depth + 1)
                        lines.append(f"{item_indent}- {encoded_key}: {encoded_val}")
                    
                    # Remaining fields
                    for k in list(item.keys())[1:]:
                        v = item[k]
                        ek = self._encode_key(k)
                        if isinstance(v, dict):
                            lines.append(f"{item_indent}  {ek}:")
                            nested = self._encode_object(v, depth + 2)
                            if nested:
                                lines.append(nested)
                        elif isinstance(v, list):
                            array_content = self._encode_array(v, depth + 1, key=ek)
                            # Adjust indent for sibling field
                            array_content = array_content.replace(item_indent, item_indent + '  ', 1)
                            lines.append(array_content)
                        else:
                            ev = self._encode_value(v, depth + 1)
                            lines.append(f"{item_indent}  {ek}: {ev}")
            elif isinstance(item, list):
                # Nested array
                inner_array = self._encode_array(item, depth + 1, key=None)
                # Remove leading indent
                inner_array = inner_array[len(item_indent):]
                lines.append(f"{item_indent}- {inner_array}")
            else:
                # Primitive
                encoded_val = self._encode_value(item, depth + 1)
                lines.append(f"{item_indent}- {encoded_val}")
        
        return '\n'.join(lines)


class TOONDecoder:
    """Decodes TOON format to Python objects following spec v2.0"""
    
    def __init__(self, indent_size: int = 2):
        self.indent_size = indent_size
    
    def decode(self, toon_str: str) -> Any:
        """Convert TOON string to Python object"""
        lines = toon_str.split('\n')
        if not lines:
            return {}
        
        # Remove trailing empty lines
        while lines and not lines[-1].strip():
            lines.pop()
        
        if not lines:
            return {}
        
        # Determine root form
        return self._decode_root(lines)
    
    def _decode_root(self, lines: List[str]) -> Any:
        """Decode root value following spec root form rules"""
        non_empty_lines = [l for l in lines if l.strip()]
        
        if not non_empty_lines:
            return {}
        
        first_line = non_empty_lines[0]
        
        # Check if first line is a root array header (no key prefix, starts with [)
        if self._get_depth(first_line) == 0 and first_line.strip().startswith('[') and ':' in first_line:
            # Root array: [N]: ...
            return self._decode_array_from_header(lines, 0, 0)[0]
        
        # Check if single primitive
        if len(non_empty_lines) == 1 and ':' not in first_line and not self._is_array_header(first_line):
            return self._parse_value(first_line.strip())
        
        # Otherwise, decode as object
        return self._decode_object(lines, 0, 0)[0]
    
    def _get_depth(self, line: str) -> int:
        """Get indentation depth of a line"""
        spaces = len(line) - len(line.lstrip(' '))
        return spaces // self.indent_size
    
    def _is_array_header(self, line: str) -> bool:
        """Check if line is an array header"""
        content = line.strip()
        return bool(re.search(r'\[\d+\]', content)) and content.endswith(':')
    
    def _decode_object(self, lines: List[str], start: int, base_depth: int) -> Tuple[Dict, int]:
        """Decode object from lines"""
        obj = {}
        i = start
        
        while i < len(lines):
            line = lines[i]
            
            if not line.strip():
                i += 1
                continue
            
            depth = self._get_depth(line)
            
            if depth < base_depth:
                break
            
            if depth > base_depth:
                i += 1
                continue
            
            content = line.strip()
            
            # Check for array header
            if self._is_array_header(content):
                key, array_val, i = self._decode_keyed_array(lines, i, depth)
                obj[key] = array_val
                continue
            
            # Key-value or nested object
            if ': ' in content:
                # key: value
                key, value = content.split(': ', 1)
                key = self._unescape_key(key)
                obj[key] = self._parse_value(value)
                i += 1
            elif content.endswith(':'):
                # Nested object or array without key prefix
                key = self._unescape_key(content[:-1])
                i += 1
                
                # Check next line
                if i < len(lines) and lines[i].strip():
                    next_depth = self._get_depth(lines[i])
                    if next_depth > depth:
                        # Nested object
                        nested_obj, i = self._decode_object(lines, i, next_depth)
                        obj[key] = nested_obj
                    else:
                        obj[key] = {}
                else:
                    obj[key] = {}
            else:
                i += 1
        
        return obj, i
    
    def _decode_keyed_array(self, lines: List[str], line_idx: int, depth: int) -> Tuple[str, Any, int]:
        """Decode array with key prefix"""
        line = lines[line_idx].strip()
        
        # Extract key and header
        match = re.match(r'^(.+?)(\[\d+[\t|]?\](?:\{[^}]+\})?):(.*)$', line)
        if not match:
            return '', [], line_idx + 1
        
        key = self._unescape_key(match.group(1))
        array_val, next_idx = self._decode_array_from_header(lines, line_idx, depth)
        
        return key, array_val, next_idx
    
    def _decode_array_from_header(self, lines: List[str], start_idx: int, depth: int) -> Tuple[List, int]:
        """Decode array starting from header line"""
        header_line = lines[start_idx].strip()
        
        # Parse header
        match = re.search(r'\[(\d+)([\t|]?)\](?:\{([^}]+)\})?:(.*)$', header_line)
        if not match:
            return [], start_idx + 1
        
        length = int(match.group(1))
        delimiter = match.group(2) if match.group(2) else ','
        if delimiter == '\t':
            delimiter = '\t'
        elif delimiter == '|':
            delimiter = '|'
        else:
            delimiter = ','
        
        fields_str = match.group(3)
        inline_values = match.group(4).strip()
        
        # Check for tabular format
        if fields_str:
            fields = self._split_by_delimiter(fields_str, delimiter)
            fields = [self._unescape_key(f.strip()) for f in fields]
            return self._decode_tabular_array(lines, start_idx + 1, depth, length, fields, delimiter)
        
        # Check for inline values
        if inline_values:
            values = self._split_by_delimiter(inline_values, delimiter)
            return [self._parse_value(v.strip()) for v in values], start_idx + 1
        
        # Expanded list format
        return self._decode_list_array(lines, start_idx + 1, depth, length)
    
    def _decode_tabular_array(self, lines: List[str], start_idx: int, depth: int, 
                              length: int, fields: List[str], delimiter: str) -> Tuple[List[Dict], int]:
        """Decode tabular array"""
        result = []
        i = start_idx
        
        for _ in range(length):
            if i >= len(lines):
                break
            
            line = lines[i]
            if not line.strip():
                i += 1
                continue
            
            line_depth = self._get_depth(line)
            if line_depth != depth + 1:
                break
            
            values = self._split_by_delimiter(line.strip(), delimiter)
            if len(values) == len(fields):
                obj = {}
                for field, value in zip(fields, values):
                    obj[field] = self._parse_value(value.strip())
                result.append(obj)
            
            i += 1
        
        return result, i
    
    def _decode_list_array(self, lines: List[str], start_idx: int, depth: int, length: int) -> Tuple[List, int]:
        """Decode expanded list array"""
        result = []
        i = start_idx
        
        for _ in range(length):
            if i >= len(lines):
                break
            
            line = lines[i]
            if not line.strip():
                i += 1
                continue
            
            line_depth = self._get_depth(line)
            if line_depth != depth + 1:
                break
            
            content = line.strip()
            if not content.startswith('- '):
                break
            
            item_content = content[2:]  # Remove '- '
            
            # Parse list item
            if self._is_array_header(item_content):
                # Nested array
                item_val, i = self._decode_array_from_header(lines, i, depth + 1)
                result.append(item_val)
            elif ': ' in item_content:
                # Object with first field on hyphen line
                obj, i = self._decode_list_item_object(lines, i, depth + 1, item_content)
                result.append(obj)
            elif item_content.endswith(':'):
                # Object with nested first field
                obj, i = self._decode_list_item_object(lines, i, depth + 1, item_content)
                result.append(obj)
            else:
                # Primitive
                result.append(self._parse_value(item_content))
                i += 1
        
        return result, i
    
    def _decode_list_item_object(self, lines: List[str], start_idx: int, depth: int, first_field: str) -> Tuple[Dict, int]:
        """Decode object that appears as a list item"""
        obj = {}
        
        # Parse first field from hyphen line
        if ': ' in first_field:
            key, value = first_field.split(': ', 1)
            obj[self._unescape_key(key)] = self._parse_value(value)
        elif first_field.endswith(':'):
            key = self._unescape_key(first_field[:-1])
            # Nested object as first field - look for content at depth+2
            i = start_idx + 1
            if i < len(lines) and self._get_depth(lines[i]) == depth + 1:
                nested_obj, i = self._decode_object(lines, i, depth + 1)
                obj[key] = nested_obj
                # Continue parsing sibling fields at depth
                return self._parse_remaining_fields(obj, lines, i, depth), i
            else:
                obj[key] = {}
                return obj, start_idx + 1
        
        # Parse remaining fields at same depth
        i = start_idx + 1
        return self._parse_remaining_fields(obj, lines, i, depth), i
    
    def _parse_remaining_fields(self, obj: Dict, lines: List[str], start_idx: int, depth: int) -> Dict:
        """Parse remaining fields of a list item object"""
        i = start_idx
        
        while i < len(lines):
            line = lines[i]
            if not line.strip():
                i += 1
                continue
            
            line_depth = self._get_depth(line)
            if line_depth < depth:
                break
            if line_depth > depth:
                i += 1
                continue
            
            content = line.strip()
            
            if ': ' in content:
                key, value = content.split(': ', 1)
                obj[self._unescape_key(key)] = self._parse_value(value)
                i += 1
            elif content.endswith(':'):
                key = self._unescape_key(content[:-1])
                i += 1
                if i < len(lines) and self._get_depth(lines[i]) > depth:
                    nested_obj, i = self._decode_object(lines, i, depth + 1)
                    obj[key] = nested_obj
                else:
                    obj[key] = {}
            else:
                i += 1
        
        return obj
    
    def _split_by_delimiter(self, text: str, delimiter: str) -> List[str]:
        """Split text by delimiter, respecting quotes"""
        if delimiter == '\t':
            delimiter = '\t'
        
        result = []
        current = ''
        in_quotes = False
        i = 0
        
        while i < len(text):
            char = text[i]
            
            if char == '"' and (i == 0 or text[i-1] != '\\'):
                in_quotes = not in_quotes
                current += char
            elif char == delimiter and not in_quotes:
                result.append(current)
                current = ''
            else:
                current += char
            
            i += 1
        
        if current or text.endswith(delimiter):
            result.append(current)
        
        return result
    
    def _parse_value(self, token: str) -> Any:
        """Parse a value token"""
        token = token.strip()
        
        if not token:
            return ''
        
        # Quoted string
        if token.startswith('"') and token.endswith('"'):
            return self._unescape_string(token[1:-1])
        
        # Boolean/null
        if token == 'true':
            return True
        if token == 'false':
            return False
        if token == 'null':
            return None
        
        # Number
        if re.match(r'^-?\d+(\.\d+)?([eE][+-]?\d+)?$', token) and not re.match(r'^0\d+$', token):
            try:
                if '.' in token or 'e' in token.lower():
                    return float(token)
                return int(token)
            except ValueError:
                pass
        
        # String
        return token
    
    def _unescape_string(self, s: str) -> str:
        """Unescape string following spec rules"""
        s = s.replace('\\\\', '\\')  
        s = s.replace('\\"', '"')
        s = s.replace('\\n', '\n')
        s = s.replace('\\r', '\r')
        s = s.replace('\\t', '\t')
        return s
    
    def _unescape_key(self, key: str) -> str:
        """Unescape key (handle quoted keys)"""
        key = key.strip()
        if key.startswith('"') and key.endswith('"'):
            return self._unescape_string(key[1:-1])
        return key


def json_to_toon(json_str: str) -> str:
    """Convert JSON string to TOON format"""
    data = json.loads(json_str)
    encoder = TOONEncoder()
    return encoder.encode(data)


def yaml_to_toon(yaml_str: str) -> str:
    """Convert YAML string to TOON format"""
    data = yaml.safe_load(yaml_str)
    encoder = TOONEncoder()
    return encoder.encode(data)


def toon_to_json(toon_str: str, indent: int = 2) -> str:
    """Convert TOON string to JSON format"""
    decoder = TOONDecoder()
    data = decoder.decode(toon_str)
    return json.dumps(data, indent=indent)


def toon_to_yaml(toon_str: str) -> str:
    """Convert TOON string to YAML format"""
    decoder = TOONDecoder()
    data = decoder.decode(toon_str)
    return yaml.dump(data, default_flow_style=False, sort_keys=False)


def json_to_yaml(json_str: str) -> str:
    """Convert JSON string to YAML format"""
    data = json.loads(json_str)
    return yaml.dump(data, default_flow_style=False, sort_keys=False)


def yaml_to_json(yaml_str: str, indent: int = 2) -> str:
    """Convert YAML string to JSON format"""
    data = yaml.safe_load(yaml_str)
    return json.dumps(data, indent=indent)
