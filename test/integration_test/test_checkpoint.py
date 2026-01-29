import asyncio
import uuid
import os 
import sys
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, END
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))
import pytest
# from config.logger import logger
from config.mongoDb import db 
from config.cache import cache
from core.AsyncRedisMongoDbSaver import AsyncMongoDBSaver

# --- 1. Define a Simple Graph ---
class State(TypedDict):
    count: int
    messages: list

def step_one(state: State):
    # logger.info(f"  [Node] Step One processing... Current count: {state['count']}")
    return {"count": state["count"] + 1, "messages": ["Step 1 Executed"]}

def step_two(state: State):
    # logger.info(f"  [Node] Step Two processing... Current count: {state['count']}")
    return {"count": state["count"] + 1, "messages": ["Step 2 Executed"]}

@pytest.mark.asyncio # Mark as async test
async def test_integration():
    # logger.info("=== STARTING CHECKPOINTER INTEGRATION TEST ===")
    
    # 1. Initialize Saver
    # Note: We pass the Wrapper Instance (db), not the raw client, per your latest code
    checkpointer = AsyncMongoDBSaver(
        mongo_db_instance=db,
        cache_manager=cache
    )

    # 2. Build Graph
    workflow = StateGraph(State)
    workflow.add_node("step_1", step_one)
    workflow.add_node("step_2", step_two)
    workflow.set_entry_point("step_1")
    workflow.add_edge("step_1", "step_2")
    workflow.add_edge("step_2", END)
    
    # Compile with Checkpointer
    app = workflow.compile(checkpointer=checkpointer)

    # 3. Generate a Test Thread ID
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id, "checkpoint_ns": ""}}
    
    # logger.info(f"Test Thread ID: {thread_id}")

    # --- TEST PHASE 1: Initial Run ---
    # logger.info("\n--- PHASE 1: Running Graph (Expect Count 0 -> 2) ---")
    initial_input = {"count": 0, "messages": []}
    
    async for output in app.astream(initial_input, config):
        pass # Just let it run to completion
    
    # Verify State in Memory
    snapshot = await app.aget_state(config)
    print(f"Final In-Memory State: {snapshot.values['count']}")
    assert snapshot.values['count'] == 2, "Graph logic failed"

    # --- TEST PHASE 2: Verify Persistence (MongoDB) ---
    # logger.info("\n--- PHASE 2: Verifying MongoDB Storage ---")
    # We query your actual collection to see if the document exists
    saved_doc = await db.find_one(
        filter={"thread_id": thread_id}, 
        collection="checkpoints", # Matches your default in init
        sort=[("checkpoint_id", -1)]
    )
    
    if saved_doc:
        print("✅ SUCCESS: Checkpoint found in MongoDB.")
        # Optional: inspect serialized structure
        # print(saved_doc['checkpoint']) 
    else:
        print("❌ FAILURE: No checkpoint found in MongoDB.")

    # --- TEST PHASE 3: Verify Caching (Redis) ---
    # logger.info("\n--- PHASE 3: Verifying Redis Cache ---")
    # We construct the key manually based on your RedisManager logic
    # Key format: {prefix}:{thread_id}:default:latest
    redis_prefix = getattr(cache, 'prefix', 'checkpoint') # Handle default if env missing
    redis_key = f"{redis_prefix}:{thread_id}:default:latest"
    
    cached_data = await cache.get(redis_key)
    
    if cached_data:
        print(f"✅ SUCCESS: Checkpoint found in Redis. Key: {redis_key}")
    else:
        print(f"❌ FAILURE: Key {redis_key} not found in Redis.")

    # --- TEST PHASE 4: Resumption (The "Memory" Test) ---
    # logger.info("\n--- PHASE 4: Testing Resumption ---")
    
    # We invoke the graph again with the SAME thread_id.
    # It should NOT start at 0. It should load state (count=2) and continue if configured, 
    # but since the graph ended, let's just check if it remembers the state.
    
    loaded_state = await app.aget_state(config)
    print(f"Reloaded State Count: {loaded_state.values['count']}")
    
    if loaded_state.values['count'] == 2:
        print("✅ SUCCESS: Graph successfully loaded state from storage.")
    else:
        print(f"❌ FAILURE: Graph reset state to {loaded_state.values['count']}.")

    # --- CLEANUP (Optional) ---
    # logger.info("\n--- CLEANUP ---")
    await checkpointer.adelete_thread(thread_id)
    print("Test data deleted.")
    
    # Close connections
    await db.close_connection()
    await cache.close()
