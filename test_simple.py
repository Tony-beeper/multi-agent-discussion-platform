#!/usr/bin/env python3
"""Simple test to verify web search works in conversations"""
import asyncio
import os
from dotenv import load_dotenv

load_dotenv()

async def test():
    # Import after env is loaded
    from main import call_llm, web_search
    
    print("=" * 70)
    print("TEST 1: Direct web search function")
    print("=" * 70)
    result = await web_search("current AI market size 2025", 2)
    print(result[:500] + "..." if len(result) > 500 else result)
    print("\n✅ Web search function works!\n")
    
    # Test OpenAI if key exists
    if os.getenv("OPENAI_API_KEY"):
        print("=" * 70)
        print("TEST 2: OpenAI with function calling")
        print("=" * 70)
        messages = [{
            "role": "user",
            "content": "Please search the web for the current market size of artificial intelligence industry in 2025. Use the search function to get real data."
        }]
        system = "You are a helpful assistant with web search capabilities. When asked to search, use the web_search function."
        
        try:
            print("Calling OpenAI...")
            response = await call_llm("openai", "gpt-4o-mini", system, messages)
            print(f"\nResponse:\n{response}\n")
            if response and len(response) > 50:
                print("✅ OpenAI responded (check if it used search)")
            else:
                print("⚠️ OpenAI response seems short")
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()
    else:
        print("⚠️ OPENAI_API_KEY not set, skipping OpenAI test")
    
    # Test Anthropic if key exists
    if os.getenv("ANTHROPIC_API_KEY"):
        print("\n" + "=" * 70)
        print("TEST 3: Anthropic with tool use")
        print("=" * 70)
        messages = [{
            "role": "user",
            "content": "Search the web to find the latest news about AI regulation in 2025. Use the search tool to verify current information."
        }]
        system = "You are a helpful assistant with web search capabilities. When asked to search, use the web_search tool."
        
        try:
            print("Calling Anthropic...")
            response = await call_llm("anthropic", "claude-sonnet-4-20250514", system, messages)
            print(f"\nResponse:\n{response}\n")
            if response and len(response) > 50:
                print("✅ Anthropic responded (check if it used search)")
            else:
                print("⚠️ Anthropic response seems short")
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()
    else:
        print("⚠️ ANTHROPIC_API_KEY not set, skipping Anthropic test")
    
    print("\n" + "=" * 70)
    print("Test complete!")
    print("=" * 70)

if __name__ == "__main__":
    asyncio.run(test())
