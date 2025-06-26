"""
Test script for the refactored airline agent system.
This script tests basic functionality of the refactored code.
"""
import asyncio
import logging
import sys
from pydantic import BaseModel
from typing import List, Dict, Any, Optional

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Import modules for testing
try:
    import main_refactored
    logger.info("Successfully imported main_refactored")
except Exception as e:
    logger.error(f"Error importing main_refactored: {e}")
    sys.exit(1)

async def test_context_creation():
    """Test context creation in the refactored version."""
    logger.info("Testing context creation...")
    
    # Refactored version
    refactored_ctx = main_refactored.create_initial_context()
    logger.info(f"Refactored context: {refactored_ctx}")
    
    # Verify it has an account number
    assert refactored_ctx.account_number is not None
    
    logger.info("Context creation test passed!")

def test_tool_definitions():
    """Test that tool definitions are properly structured."""
    logger.info("Testing tool definitions...")
    
    # Check that tools are defined
    assert hasattr(main_refactored, 'faq_lookup_tool')
    assert hasattr(main_refactored, 'update_seat')
    assert hasattr(main_refactored, 'flight_status_tool')
    assert hasattr(main_refactored, 'baggage_tool')
    assert hasattr(main_refactored, 'display_seat_map')
    assert hasattr(main_refactored, 'cancel_flight')
    
    # Check tool attributes
    faq_tool = main_refactored.faq_lookup_tool
    assert hasattr(faq_tool, 'name')
    assert faq_tool.name == 'faq_lookup_tool'
    assert hasattr(faq_tool, 'description')
    
    logger.info("Tool definitions test passed!")

def test_error_handling_setup():
    """Test that error handling is set up in the refactored version."""
    logger.info("Testing error handling setup...")
    
    # Check that the code has try/except blocks
    with open("main_refactored.py", "r") as f:
        content = f.read()
        
    # Count the number of try/except blocks
    try_count = content.count("try:")
    except_count = content.count("except ")
    
    logger.info(f"Found {try_count} try blocks and {except_count} except blocks")
    
    # Verify we have a reasonable number of error handlers
    assert try_count >= 5, "Not enough error handling"
    assert except_count >= 5, "Not enough exception handlers"
    
    logger.info("Error handling setup test passed!")

async def test_agent_structure():
    """Test that the agent structure is properly defined."""
    logger.info("Testing agent structure...")
    
    # Check that all agents are defined
    agents = main_refactored.get_all_agents()
    assert len(agents) == 5
    assert "Triage Agent" in agents
    assert "FAQ Agent" in agents
    assert "Seat Booking Agent" in agents
    assert "Flight Status Agent" in agents
    assert "Cancellation Agent" in agents
    
    # Check that handoffs are properly set up
    triage = agents["Triage Agent"]
    assert len(triage.handoffs) == 4
    
    logger.info("Agent structure test passed!")

async def main():
    """Run all tests."""
    logger.info("Starting tests...")
    
    await test_context_creation()
    test_tool_definitions()
    test_error_handling_setup()
    await test_agent_structure()
    
    logger.info("All tests completed successfully!")

if __name__ == "__main__":
    asyncio.run(main())