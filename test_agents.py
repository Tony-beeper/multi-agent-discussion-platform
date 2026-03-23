#!/usr/bin/env python3
"""Test all agents to ensure they work correctly"""
import asyncio
import os
from dotenv import load_dotenv

load_dotenv()

async def test_agent(provider, model, name):
    """Test a single agent"""
    from main import call_llm, build_agent_system_prompt
    
    print(f"\n{'='*70}")
    print(f"Testing {name} ({provider} - {model})")
    print(f"{'='*70}")
    
    try:
        system = build_agent_system_prompt(
            {"name": name, "role": "Tester", "provider": provider, "model": model, "color": "#000"},
            [],
            0,
            topic="Test topic"
        )
        
        messages = [{
            "role": "user",
            "content": "Say hello and introduce yourself in one sentence."
        }]
        
        print(f"Calling {provider} API...")
        response = await call_llm(provider, model, system, messages)
        
        if response and len(response) > 10:
            print(f"✅ {name} responded successfully!")
            print(f"Response: {response[:200]}...")
            return True
        else:
            print(f"❌ {name} returned empty or very short response")
            print(f"Response: {response}")
            return False
            
    except Exception as e:
        print(f"❌ {name} failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Test all agents"""
    print("="*70)
    print("TESTING ALL AGENTS")
    print("="*70)
    
    # Test OpenAI
    if os.getenv("OPENAI_API_KEY"):
        result1 = await test_agent("openai", "gpt-4o", "Alex (OpenAI)")
        result2 = await test_agent("openai", "gpt-4o-mini", "Taylor (OpenAI Mini)")
    else:
        print("\n⚠️ OPENAI_API_KEY not set, skipping OpenAI tests")
        result1 = result2 = None
    
    # Test Anthropic
    if os.getenv("ANTHROPIC_API_KEY"):
        result3 = await test_agent("anthropic", "claude-opus-4-6", "Jordan (Claude Opus 4.6)")
        result4 = await test_agent("anthropic", "claude-sonnet-4-6", "Casey (Claude Sonnet 4.6)")
    else:
        print("\n⚠️ ANTHROPIC_API_KEY not set, skipping Anthropic tests")
        result3 = result4 = None
    
    # Test Google
    if os.getenv("GOOGLE_API_KEY"):
        result5 = await test_agent("google", "gemini-3.1-pro", "Sam (Gemini)")
        result6 = await test_agent("google", "gemini-3.1-pro", "Morgan (Gemini)")
    else:
        print("\n⚠️ GOOGLE_API_KEY not set, skipping Google tests")
        result5 = result6 = None
    
    # Summary
    print(f"\n{'='*70}")
    print("TEST SUMMARY")
    print(f"{'='*70}")
    results = [r for r in [result1, result2, result3, result4, result5, result6] if r is not None]
    if results:
        passed = sum(results)
        total = len(results)
        print(f"Passed: {passed}/{total}")
        if passed == total:
            print("✅ All agents working!")
        else:
            print(f"❌ {total - passed} agent(s) failed")
    else:
        print("⚠️ No API keys set, no tests run")

if __name__ == "__main__":
    asyncio.run(main())
