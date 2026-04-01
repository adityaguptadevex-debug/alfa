import sys
import os
import json
import asyncio

# Put the app directory in the path
sys.path.append(r'C:\Users\AdityaGupta_jtu92ns\.gemini\antigravity\scratch\resume_ai')

from app.services.transformer import ResumeTransformer
from app.models.resume import ResumeData
from app.models.job import JobRequirements

class MockAI:
    async def complete(self, system, user):
        # Return a simple summary JSON for _generate_summary
        return json.dumps({"summary": "Mock summary"})

async def test_skill_prioritization():
    ai = MockAI()
    transformer = ResumeTransformer(ai)
    
    # Mock data
    resume = ResumeData(full_name="Test", email="test@test.com", experience=[], skills=[], education=[], summary="")
    job = JobRequirements(role_title="Dev", experience_level="Mid", required_skills=[], preferred_skills=[], keywords=[], tone="Formal", responsibilities=[])
    
    # Test: skill_content should be used
    # This just verifies the code paths for transform/create_from_scratch work with skill_content
    result = await transformer.transform(resume, job, skill_name="Professional", skill_content="Custom Content")
    print("Transformation with custom content successful.")
    
    # Test create_from_scratch
    result_create = await transformer.create_from_scratch(job, {"name": "Test"}, skill_content="Custom Content")
    print("Creation with custom content successful.")

def test_load_skill():
    transformer = ResumeTransformer(MockAI())
    content = transformer._load_skill("Professional")
    print(f"Professional skill loaded: {len(content)} chars")
    assert "Professional Resume Style" in content

if __name__ == "__main__":
    try:
        test_load_skill()
        asyncio.run(test_skill_prioritization())
        print("All tests passed!")
    except Exception as e:
        print(f"Test failed: {e}")
        import traceback
        traceback.print_exc()
