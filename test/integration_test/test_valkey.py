import pytest
import pytest_asyncio # <--- 1. Import this
import asyncio
import uuid
import os
import sys

# Ensure we can import from config
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))

# Import the CLASS, not the instance
from config.cache import CacheManager

# <--- 2. Use @pytest_asyncio.fixture instead of @pytest.fixture
@pytest_asyncio.fixture
async def redis_service():
    """
    Fixture to create a fresh RedisManager for each test 
    and ensure it closes properly.
    """
    manager = CacheManager(type="valkey")
    yield manager
    await manager.close()

@pytest.mark.asyncio
async def test_valkey_connection(redis_service):
    """Test 1: Basic Connectivity"""
    print("\n--- Testing Valkey Ping ---")
    is_connected = await redis_service.ping()
    assert is_connected is True
    print("✅ Valkey Ping Successful")

@pytest.mark.asyncio
async def test_valkey_basic_ops(redis_service):
    """Test 2: Basic Get/Set/Delete"""
    print("\n--- Testing Basic Set/Get ---")
    key = f"test_key_{uuid.uuid4()}"
    value = {"name": "Valkey", "status": "Active"}
    
    # Test Set
    await redis_service.set(key, value, ttl=60)
    
    # Test Get
    fetched_value = await redis_service.get(key)
    assert fetched_value == value
    print(f"✅ Set/Get Verified: {fetched_value}")
    
    # Cleanup
    await redis_service.client.delete(key)

@pytest.mark.asyncio
async def test_valkey_checkpoint_logic(redis_service):
    """Test 3: LangGraph Checkpoint Logic (Set, Get, List, Latest)"""
    print("\n--- Testing Checkpoint Logic ---")
    
    thread_id = str(uuid.uuid4())
    ns = ""
    
    # Mock Data mimicking a LangGraph checkpoint
    cp_1_id = "checkpoint_1"
    cp_1_data = {"checkpoint_id": cp_1_id, "step": 1, "content": "Start"}
    
    cp_2_id = "checkpoint_2"
    cp_2_data = {"checkpoint_id": cp_2_id, "step": 2, "content": "Process"}
    
    # 1. Save Checkpoint 1
    await redis_service.set_checkpoint(thread_id, ns, cp_1_id, cp_1_data)
    
    # 2. Save Checkpoint 2 (Latest)
    await redis_service.set_checkpoint(thread_id, ns, cp_2_id, cp_2_data)
    
    # 3. Verify 'Latest' Pointer
    latest = await redis_service.get_checkpoint(thread_id, ns, None) # None = latest
    assert latest["checkpoint_id"] == cp_2_id
    print("✅ Latest pointer points to CP 2")
    
    # 4. Verify Specific Retrieval
    fetched_cp_1 = await redis_service.get_checkpoint(thread_id, ns, cp_1_id)
    assert fetched_cp_1["content"] == "Start"
    print("✅ Specific ID retrieval verified")
    
    # 5. Verify Listing
    checkpoints = await redis_service.list_checkpoints(thread_id, ns)
    assert len(checkpoints) == 2
    # Ensure sorting is correct (Newest first)
    assert checkpoints[0]["checkpoint_id"] == cp_2_id
    assert checkpoints[1]["checkpoint_id"] == cp_1_id
    print("✅ Listing logic verified (Sorted Descending)")
    
    # 6. Verify Invalidation
    await redis_service.invalidate_checkpoint(thread_id, clear_all=True)
    checkpoints_after = await redis_service.list_checkpoints(thread_id, ns)
    assert checkpoints_after is None or len(checkpoints_after) == 0
    print("✅ Invalidation verified")