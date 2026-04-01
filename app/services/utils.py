import json
import re

def _fix_truncated_json(json_str: str) -> str:
    """Attempt to fix truncated JSON by adding missing closing braces and brackets."""
    stack = []
    in_string = False
    escaped = False
    
    for i, char in enumerate(json_str):
        if escaped:
            escaped = False
            continue
        if char == '\\':
            escaped = True
            continue
        if char == '"':
            in_string = not in_string
            continue
        if not in_string:
            if char == '{' or char == '[':
                stack.append(char)
            elif char == '}':
                if stack and stack[-1] == '{':
                    stack.pop()
            elif char == ']':
                if stack and stack[-1] == '[':
                    stack.pop()
    
    # If in the middle of a string, close it
    if in_string:
        json_str += '"'
        
    # Close open braces/brackets in reverse order
    while stack:
        opener = stack.pop()
        if opener == '{':
            json_str += '}'
        else:
            json_str += ']'
            
    return json_str

def parse_ai_json(response: str) -> dict:
    """Robustly parse JSON from AI response, handling markdown blocks, prose, and truncation."""
    if not response or not isinstance(response, str):
        raise ValueError("AI returned an empty or non-string response.")
        
    # Clean up common AI artifacts
    response = response.strip()
    
    # 1. Try direct JSON parsing
    try:
        return json.loads(response)
    except json.JSONDecodeError:
        pass
        
    # 2. Try to find JSON in markdown code blocks
    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", response, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    # 3. Handle cases where the AI omits outer braces but it's a key-value structure
    if not response.startswith('{') and re.search(r'^\s*".*?"\s*:\s*[\[\{]', response, re.MULTILINE):
        try:
            json_candidate = "{" + response + "}"
            return json.loads(json_candidate)
        except json.JSONDecodeError:
            pass
            
    # 4. Try to find the first { and last } in the string
    start = response.find('{')
    end = response.rfind('}')
    if start != -1:
        if end != -1 and end > start:
            json_str = response[start:end+1]
        else:
            # Maybe it's truncated and missing the closing brace
            json_str = response[start:]
            
        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            # Try fixing truncated JSON
            try:
                fixed = _fix_truncated_json(json_str)
                return json.loads(fixed)
            except:
                # Try simple cleanup
                try:
                    cleaned = json_str.replace('\n', ' ').replace('\r', '')
                    return json.loads(cleaned)
                except:
                    pass
            
    raise ValueError(f"AI response did not contain valid JSON. Response started with: {response[:100]}...")
