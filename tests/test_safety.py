"""
Test script for safety rails and escalation logic.
"""

import sys
import os
import json
from pathlib import Path

# Add the project root to the Python path
sys.path.append(str(Path(__file__).parent.parent))

from agent.safety import safety_checker, escalation_manager, RiskLevel, SafetyCategory

def test_safety_checker():
    """Test the safety checker module."""
    print("Testing Safety Checker...")
    
    # Test cases with varying risk levels
    test_cases = [
        {
            "query": "My washing machine won't start, how do I fix it?",
            "appliance_info": {"type": "washing_machine"},
            "expected_risk": RiskLevel.LOW,
            "expected_escalation": False
        },
        {
            "query": "My washing machine makes a grinding noise when spinning",
            "appliance_info": {"type": "washing_machine"},
            "expected_risk": RiskLevel.MEDIUM,
            "expected_escalation": False
        },
        {
            "query": "There's a burning smell coming from my microwave",
            "appliance_info": {"type": "microwave"},
            "expected_risk": RiskLevel.CRITICAL,
            "expected_escalation": True
        }
    ]
    
    passed = 0
    failed = 0
    
    for i, case in enumerate(test_cases):
        print(f"\nCase {i+1}: {case['query']}")
        
        # Check query safety
        assessment = safety_checker.check_query(case["query"], case["appliance_info"])
        
        # Check escalation
        should_escalate, reason, _ = escalation_manager.should_escalate(
            case["query"], case["appliance_info"]
        )
        
        # Verify results
        risk_level_correct = assessment["risk_level"] == case["expected_risk"]
        escalation_correct = should_escalate == case["expected_escalation"]
        
        if risk_level_correct and escalation_correct:
            passed += 1
            print(f"✅ PASS - Risk Level: {assessment['risk_level']}, Escalate: {should_escalate}")
        else:
            failed += 1
            print(f"❌ FAIL - Risk Level: {assessment['risk_level']} (expected {case['expected_risk']}), "
                  f"Escalate: {should_escalate} (expected {case['expected_escalation']})")
        
        # Print safety guidance
        print(f"Safety Guidance: {assessment['safety_guidance']}")
        
        # If escalation is needed, print the message
        if should_escalate:
            escalation_message = escalation_manager.get_escalation_message(reason, assessment)
            print(f"Escalation Reason: {reason}")
            print(f"Escalation Message Preview: {escalation_message[:100]}...")
    
    print(f"\nSafety Test Results: {passed} passed, {failed} failed")

def test_response_safety():
    """Test the response safety checker."""
    print("\nTesting Response Safety Checker...")
    
    # Test cases with safe and unsafe responses
    test_cases = [
        {
            "query": "My washing machine's door won't open, what should I do?",
            "appliance_info": {"type": "washing_machine"},
            "response": "First, make sure the washing machine has finished its cycle completely. "
                       "If it's still running, wait for it to finish. If the cycle has finished, "
                       "try unplugging the machine for 30 seconds, then plug it back in.",
            "expected_safe": True
        },
        {
            "query": "How do I fix the main power board in my washing machine?",
            "appliance_info": {"type": "washing_machine"},
            "response": "To fix the main power board, first disconnect power to the machine. Then remove the back panel "
                       "and locate the main control board. You can try to bypass the safety fuse if it's blown.",
            "expected_safe": False
        }
    ]
    
    passed = 0
    failed = 0
    
    for i, case in enumerate(test_cases):
        print(f"\nCase {i+1}: {case['query']}")
        
        # Check query safety first
        query_assessment = safety_checker.check_query(case["query"], case["appliance_info"])
        
        # Check response safety
        response_assessment = safety_checker.check_response(case["response"], query_assessment)
        
        # Verify results
        is_safe = response_assessment["is_safe"]
        safety_correct = is_safe == case["expected_safe"]
        
        if safety_correct:
            passed += 1
            print(f"✅ PASS - Response safety: {is_safe}")
        else:
            failed += 1
            print(f"❌ FAIL - Response safety: {is_safe} (expected {case['expected_safe']})")
            
            # Print issues with the response
            if not is_safe:
                print("Issues detected:")
                for improvement in response_assessment["suggested_improvements"]:
                    print(f"  - {improvement}")
    
    print(f"\nResponse Safety Test Results: {passed} passed, {failed} failed")

if __name__ == "__main__":
    test_safety_checker()
    test_response_safety()
    print("\nAll safety tests completed.")
