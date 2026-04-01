
import sys
import os

# Add the project root to sys.path
sys.path.append(r"C:\Users\AdityaGupta_jtu92ns\.gemini\antigravity\scratch\resume_ai")

from app.services.utils import parse_ai_json

def test_parsing():
    # Example 1: Response starting with newline and "modified_bullets" (Missing outer braces)
    bad_response_1 = '\n "modified_bullets": [\n    {\n      "role_index": 0,\n      "bullet_index": 2,\n      "new_text": "Improved bullet"\n    }\n  ]'
    
    print("Testing Example 1 (Missing outer braces)...")
    try:
        result = parse_ai_json(bad_response_1)
        print("Success:", result)
        if "modified_bullets" in result:
            print("Verified: 'modified_bullets' key found.")
        else:
            print("Failed: 'modified_bullets' key NOT found.")
    except Exception as e:
        print("Failed with error:", e)

    # Example 2: Response with leading prose
    bad_response_2 = 'Here is the JSON:\n{\n  "modified_bullets": []\n}'
    print("\nTesting Example 2 (Leading prose)...")
    try:
        result = parse_ai_json(bad_response_2)
        print("Success:", result)
    except Exception as e:
        print("Failed:", e)

if __name__ == "__main__":
    test_parsing()
