"""
API for Airline Customer Service Agent System
This module provides the FastAPI endpoints for the agent system.
"""
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any, Union
from uuid import uuid4
import time
import logging
import json
import traceback

from main_refactored import (
    triage_agent,
    get_all_agents,
    create_initial_context,
)

from agents import (
    Runner,
    ItemHelpers,
    MessageOutputItem,
    HandoffOutputItem,
    ToolCallItem,
    ToolCallOutputItem,
    InputGuardrailTripwireTriggered,
    Handoff,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(title="Airline Customer Service API")

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =========================
# Models
# =========================

class ChatRequest(BaseModel):
    conversation_id: Optional[str] = None
    message: str

class MessageResponse(BaseModel):
    content: str
    agent: str

class AgentEvent(BaseModel):
    id: str
    type: str
    agent: str
    content: str
    metadata: Optional[Dict[str, Any]] = None
    timestamp: Optional[float] = None

class GuardrailCheck(BaseModel):
    id: str
    name: str
    input: str
    reasoning: str
    passed: bool
    timestamp: float

class ChatResponse(BaseModel):
    conversation_id: str
    current_agent: str
    messages: List[MessageResponse]
    events: List[AgentEvent]
    context: Dict[str, Any]
    agents: List[Dict[str, Any]]
    guardrails: List[GuardrailCheck] = []

# =========================
# In-memory store for conversation state
# =========================

class ConversationStore:
    """Abstract base class for conversation storage."""
    def get(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """Get conversation state by ID."""
        raise NotImplementedError()

    def save(self, conversation_id: str, state: Dict[str, Any]) -> None:
        """Save conversation state."""
        raise NotImplementedError()
    
    def delete(self, conversation_id: str) -> bool:
        """Delete conversation state."""
        raise NotImplementedError()

class InMemoryConversationStore(ConversationStore):
    """In-memory implementation of conversation storage."""
    
    def __init__(self):
        self._conversations: Dict[str, Dict[str, Any]] = {}
    
    def get(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """Get conversation state by ID."""
        return self._conversations.get(conversation_id)

    def save(self, conversation_id: str, state: Dict[str, Any]) -> None:
        """Save conversation state."""
        self._conversations[conversation_id] = state
    
    def delete(self, conversation_id: str) -> bool:
        """Delete conversation state."""
        if conversation_id in self._conversations:
            del self._conversations[conversation_id]
            return True
        return False

# TODO: when deploying this app in scale, switch to your own production-ready implementation
conversation_store = InMemoryConversationStore()

# =========================
# Helpers
# =========================

def _get_agent_by_name(name: str):
    """Return the agent object by name."""
    agents = get_all_agents()
    return agents.get(name, triage_agent)

def _get_guardrail_name(g) -> str:
    """Extract a friendly guardrail name."""
    try:
        name_attr = getattr(g, "name", None)
        if isinstance(name_attr, str) and name_attr:
            return name_attr
        guard_fn = getattr(g, "guardrail_function", None)
        if guard_fn is not None and hasattr(guard_fn, "__name__"):
            return guard_fn.__name__.replace("_", " ").title()
        fn_name = getattr(g, "__name__", None)
        if isinstance(fn_name, str) and fn_name:
            return fn_name.replace("_", " ").title()
        return str(g)
    except Exception as e:
        logger.error(f"Error getting guardrail name: {e}")
        return "Unknown Guardrail"

def _build_agents_list() -> List[Dict[str, Any]]:
    """Build a list of all available agents and their metadata."""
    try:
        def make_agent_dict(agent):
            return {
                "name": agent.name,
                "description": getattr(agent, "handoff_description", ""),
                "handoffs": [getattr(h, "agent_name", getattr(h, "name", "")) for h in getattr(agent, "handoffs", [])],
                "tools": [getattr(t, "name", getattr(t, "__name__", "")) for t in getattr(agent, "tools", [])],
                "input_guardrails": [_get_guardrail_name(g) for g in getattr(agent, "input_guardrails", [])],
            }
        
        agents = get_all_agents()
        return [make_agent_dict(agent) for agent in agents.values()]
    except Exception as e:
        logger.error(f"Error building agents list: {e}")
        return []

# =========================
# Error handling middleware
# =========================

@app.middleware("http")
async def error_handling_middleware(request: Request, call_next):
    """Global error handling middleware."""
    try:
        return await call_next(request)
    except Exception as e:
        logger.error(f"Unhandled exception: {e}")
        logger.error(traceback.format_exc())
        return {
            "error": "Internal server error",
            "message": str(e),
            "status_code": 500
        }

# =========================
# Main Chat Endpoint
# =========================

@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(req: ChatRequest):
    """
    Main chat endpoint for agent orchestration.
    Handles conversation state, agent routing, and guardrail checks.
    """
    try:
        # Validate input
        if req.message is None:
            req.message = ""
        
        # Initialize or retrieve conversation state
        is_new = not req.conversation_id or conversation_store.get(req.conversation_id) is None
        
        if is_new:
            conversation_id: str = uuid4().hex
            ctx = create_initial_context()
            current_agent_name = triage_agent.name
            state: Dict[str, Any] = {
                "input_items": [],
                "context": ctx,
                "current_agent": current_agent_name,
            }
            if req.message.strip() == "":
                conversation_store.save(conversation_id, state)
                return ChatResponse(
                    conversation_id=conversation_id,
                    current_agent=current_agent_name,
                    messages=[],
                    events=[],
                    context=ctx.model_dump(),
                    agents=_build_agents_list(),
                    guardrails=[],
                )
        else:
            conversation_id = req.conversation_id  # type: ignore
            state = conversation_store.get(conversation_id)
            if state is None:
                # Handle expired or invalid conversation ID
                logger.warning(f"Invalid conversation ID: {conversation_id}")
                raise HTTPException(status_code=404, detail="Conversation not found")

        current_agent = _get_agent_by_name(state["current_agent"])
        state["input_items"].append({"content": req.message, "role": "user"})
        
        # Store original context for comparison later
        try:
            old_context = state["context"].model_dump().copy()
        except AttributeError:
            # Handle older Pydantic versions
            old_context = state["context"].dict().copy()
            
        guardrail_checks: List[GuardrailCheck] = []

        try:
            result = await Runner.run(current_agent, state["input_items"], context=state["context"])
        except InputGuardrailTripwireTriggered as e:
            # Handle guardrail tripwire
            failed = e.guardrail_result.guardrail
            gr_output = e.guardrail_result.output.output_info
            gr_reasoning = getattr(gr_output, "reasoning", "")
            gr_input = req.message
            gr_timestamp = time.time() * 1000
            
            # Record all guardrail results
            for g in current_agent.input_guardrails:
                guardrail_checks.append(GuardrailCheck(
                    id=uuid4().hex,
                    name=_get_guardrail_name(g),
                    input=gr_input,
                    reasoning=(gr_reasoning if g == failed else ""),
                    passed=(g != failed),
                    timestamp=gr_timestamp,
                ))
                
            refusal = "Sorry, I can only answer questions related to airline travel."
            state["input_items"].append({"role": "assistant", "content": refusal})
            conversation_store.save(conversation_id, state)
            
            return ChatResponse(
                conversation_id=conversation_id,
                current_agent=current_agent.name,
                messages=[MessageResponse(content=refusal, agent=current_agent.name)],
                events=[],
                context=state["context"].model_dump() if hasattr(state["context"], "model_dump") else state["context"].dict(),
                agents=_build_agents_list(),
                guardrails=guardrail_checks,
            )

        messages: List[MessageResponse] = []
        events: List[AgentEvent] = []
        event_timestamp = time.time() * 1000

        # Process result items
        for item in result.new_items:
            if isinstance(item, MessageOutputItem):
                text = ItemHelpers.text_message_output(item)
                messages.append(MessageResponse(content=text, agent=item.agent.name))
                events.append(AgentEvent(
                    id=uuid4().hex, 
                    type="message", 
                    agent=item.agent.name, 
                    content=text,
                    timestamp=event_timestamp
                ))
                
            # Handle handoff output and agent switching
            elif isinstance(item, HandoffOutputItem):
                # Record the handoff event
                events.append(
                    AgentEvent(
                        id=uuid4().hex,
                        type="handoff",
                        agent=item.source_agent.name,
                        content=f"{item.source_agent.name} -> {item.target_agent.name}",
                        metadata={"source_agent": item.source_agent.name, "target_agent": item.target_agent.name},
                        timestamp=event_timestamp
                    )
                )
                
                # If there is an on_handoff callback defined for this handoff, show it as a tool call
                from_agent = item.source_agent
                to_agent = item.target_agent
                
                # Find the Handoff object on the source agent matching the target
                try:
                    ho = next(
                        (h for h in getattr(from_agent, "handoffs", [])
                         if isinstance(h, Handoff) and getattr(h, "agent_name", None) == to_agent.name),
                        None,
                    )
                    
                    if ho:
                        fn = ho.on_invoke_handoff
                        fv = fn.__code__.co_freevars
                        cl = fn.__closure__ or []
                        if "on_handoff" in fv:
                            idx = fv.index("on_handoff")
                            if idx < len(cl) and cl[idx].cell_contents:
                                cb = cl[idx].cell_contents
                                cb_name = getattr(cb, "__name__", repr(cb))
                                events.append(
                                    AgentEvent(
                                        id=uuid4().hex,
                                        type="tool_call",
                                        agent=to_agent.name,
                                        content=cb_name,
                                        timestamp=event_timestamp
                                    )
                                )
                except Exception as e:
                    logger.error(f"Error processing handoff: {e}")
                    
                current_agent = item.target_agent
                
            elif isinstance(item, ToolCallItem):
                try:
                    tool_name = getattr(item.raw_item, "name", None)
                    raw_args = getattr(item.raw_item, "arguments", None)
                    tool_args: Any = raw_args
                    
                    if isinstance(raw_args, str):
                        try:
                            tool_args = json.loads(raw_args)
                        except Exception:
                            pass
                            
                    events.append(
                        AgentEvent(
                            id=uuid4().hex,
                            type="tool_call",
                            agent=item.agent.name,
                            content=tool_name or "",
                            metadata={"tool_args": tool_args},
                            timestamp=event_timestamp
                        )
                    )
                    
                    # If the tool is display_seat_map, send a special message so the UI can render the seat selector.
                    if tool_name == "display_seat_map":
                        messages.append(
                            MessageResponse(
                                content="DISPLAY_SEAT_MAP",
                                agent=item.agent.name,
                            )
                        )
                except Exception as e:
                    logger.error(f"Error processing tool call: {e}")
                    
            elif isinstance(item, ToolCallOutputItem):
                try:
                    events.append(
                        AgentEvent(
                            id=uuid4().hex,
                            type="tool_output",
                            agent=item.agent.name,
                            content=str(item.output),
                            metadata={"tool_result": item.output},
                            timestamp=event_timestamp
                        )
                    )
                except Exception as e:
                    logger.error(f"Error processing tool output: {e}")

        # Check for context changes
        try:
            new_context = state["context"].model_dump() if hasattr(state["context"], "model_dump") else state["context"].dict()
            changes = {k: new_context[k] for k in new_context if old_context.get(k) != new_context[k]}
            
            if changes:
                events.append(
                    AgentEvent(
                        id=uuid4().hex,
                        type="context_update",
                        agent=current_agent.name,
                        content="",
                        metadata={"changes": changes},
                        timestamp=event_timestamp
                    )
                )
        except Exception as e:
            logger.error(f"Error detecting context changes: {e}")

        # Update conversation state
        state["input_items"] = result.to_input_list()
        state["current_agent"] = current_agent.name
        conversation_store.save(conversation_id, state)

        # Build guardrail results: mark failures (if any), and any others as passed
        final_guardrails: List[GuardrailCheck] = []
        for g in getattr(current_agent, "input_guardrails", []):
            try:
                name = _get_guardrail_name(g)
                failed = next((gc for gc in guardrail_checks if gc.name == name), None)
                
                if failed:
                    final_guardrails.append(failed)
                else:
                    final_guardrails.append(GuardrailCheck(
                        id=uuid4().hex,
                        name=name,
                        input=req.message,
                        reasoning="",
                        passed=True,
                        timestamp=time.time() * 1000,
                    ))
            except Exception as e:
                logger.error(f"Error processing guardrail results: {e}")

        # Prepare context for response
        context_dict = state["context"].model_dump() if hasattr(state["context"], "model_dump") else state["context"].dict()
        
        return ChatResponse(
            conversation_id=conversation_id,
            current_agent=current_agent.name,
            messages=messages,
            events=events,
            context=context_dict,
            agents=_build_agents_list(),
            guardrails=final_guardrails,
        )
        
    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}")
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

# =========================
# Health Check Endpoint
# =========================

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "timestamp": time.time()}

# =========================
# Reset Conversation Endpoint
# =========================

@app.delete("/conversations/{conversation_id}")
async def reset_conversation(conversation_id: str):
    """Reset/delete a conversation."""
    success = conversation_store.delete(conversation_id)
    if not success:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"status": "success", "message": "Conversation reset"}