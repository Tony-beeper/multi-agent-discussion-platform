#!/usr/bin/env python3
"""Test a simple 1-turn conversation with 2 agents"""
import asyncio
import os
from dotenv import load_dotenv

load_dotenv()

async def test_conversation():
    """Test a simple conversation between 2 agents"""
    from main import call_llm, build_agent_system_prompt
    
    print("="*70)
    print("TESTING SIMPLE 1-TURN CONVERSATION")
    print("="*70)
    
    topic = "AI-powered fitness app"
    
    # Agent 1: OpenAI
    agent1 = {
        "name": "Alex",
        "provider": "openai",
        "model": "gpt-4o",
        "role": "Founder & CEO",
        "color": "#10a37f"
    }
    
    # Agent 2: Anthropic
    agent2 = {
        "name": "Jordan",
        "provider": "anthropic",
        "model": "claude-opus-4-6",
        "role": "CTO & Tech Lead",
        "color": "#d97706"
    }
    
    try:
        # Agent 1 speaks first
        print(f"\n{agent1['name']} ({agent1['provider']}) speaking...")
        system1 = build_agent_system_prompt(agent1, [], 0, topic=topic)
        messages1 = [{"role": "user", "content": f"Let's brainstorm about: {topic}. Give a brief initial idea."}]
        
        response1 = await call_llm(
            agent1["provider"],
            agent1["model"],
            system1,
            messages1
        )
        
        print(f"✅ {agent1['name']} responded:")
        print(f"   {response1[:150]}...")
        
        # Agent 2 responds to Agent 1
        print(f"\n{agent2['name']} ({agent2['provider']}) responding...")
        system2 = build_agent_system_prompt(agent2, [], 0, topic=topic)
        messages2 = [
            {"role": "user", "content": f"Let's brainstorm about: {topic}."},
            {"role": "assistant", "content": response1},
            {"role": "user", "content": "What do you think about this idea? Give a brief response."}
        ]
        
        response2 = await call_llm(
            agent2["provider"],
            agent2["model"],
            system2,
            messages2
        )
        
        print(f"✅ {agent2['name']} responded:")
        print(f"   {response2[:150]}...")
        
        print("\n" + "="*70)
        print("✅ CONVERSATION TEST PASSED!")
        print("="*70)
        return True
        
    except Exception as e:
        print(f"\n❌ CONVERSATION TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    result = asyncio.run(test_conversation())
    exit(0 if result else 1)
