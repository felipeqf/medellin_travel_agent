import chainlit as cl
from src.modules.logic import graph
from src.utils.langfuse_client import langfuse_client, is_langfuse_configured
from langfuse.langchain import CallbackHandler

# Google OAuth configuration
@cl.oauth_callback
async def oauth_callback(
    provider_id: str,
    token: str,
    raw_user_data: dict,
    default_user: cl.User,
) -> cl.User | None:
    """
    This function is called when the user authenticates via OAuth.
    It receives the user data from Google and creates a Chainlit user.
    """
    if provider_id == "google":
        # Extract user information from Google OAuth response
        return cl.User(
            identifier=raw_user_data["email"],
            metadata={
                "name": raw_user_data.get("name", ""),
                "email": raw_user_data["email"],
                "picture": raw_user_data.get("picture", ""),
                "provider": "google"
            }
        )
    return None

def process_message_content(content):
    """
    Helper to handle potential list-based content (e.g. from Anthropic/Google models)
    and ensure we return a plain string.
    """
    if isinstance(content, list):
        return "".join(
            block.get("text", "") 
            for block in content 
            if isinstance(block, dict) and block.get("type") == "text"
        )
    return content if content else ""

@cl.on_chat_start
async def on_chat_start():
    user = cl.user_session.get("user")
    session_id = cl.user_session.get("id")
    cl.user_session.set("config", {"configurable": {"thread_id": session_id}})
    
    # Store user info for Langfuse if configured
    if is_langfuse_configured() and user:
        user_email = user.metadata.get("email", "anonymous")
        user_name = user.metadata.get("name", "Anonymous User")
        cl.user_session.set("langfuse_user_info", {
            "email": user_email,
            "name": user_name,
            "session_id": session_id
        })
        print(f"Langfuse user info stored for {user_email}")

    # Personalized greeting with user's name
    user_name = user.metadata.get("name", "").split()[0] if user and user.metadata.get("name") else "there"
    await cl.Message(content=f"Hello {user_name}! I'm your Medellin travel expert. Tell me what kind of trip you're planning!").send()

@cl.on_message
async def on_message(message: cl.Message):
    config = cl.user_session.get("config")
    user_info = cl.user_session.get("langfuse_user_info", {})
    
    # Store observation references
    observations = {}
    
    # Create a main trace for this conversation
    if is_langfuse_configured() and langfuse_client:
        try:
            # Create main observation for the entire conversation
            with langfuse_client.start_as_current_observation(
                as_type="span",
                name="multi_agent_travel_conversation",
                input={"user_message": message.content}
            ) as trace_root:
                
                # Store the trace root context manager (not the object itself)
                observations["main_trace"] = trace_root
                
                # Configure trace attributes
                from langfuse import propagate_attributes
                with propagate_attributes(
                    user_id=user_info.get("email", "anonymous"),
                    session_id=user_info.get("session_id", "unknown"),
                    metadata={
                        "user_name": user_info.get("name", "Anonymous"),
                        "interface": "chainlit",
                        "message_id": message.id
                    },
                    tags=["medellin", "multi-agent", "travel", "chainlit"]
                ):
                    # Create a callback handler for LangChain/LangGraph
                    langfuse_handler = CallbackHandler()
                    cl.user_session.set("langfuse_handler", langfuse_handler)
                    
                    print(f"Langfuse trace started for message")
                    
                    # Store observations dict in session
                    cl.user_session.set("langfuse_observations", observations)
                    
                    # Now execute the graph within this observation context
                    await execute_graph_with_langfuse(
                        message, config, langfuse_handler, observations, user_info
                    )
                    
                    # Score the conversation
                    trace_root.score(
                        name="conversation_quality",
                        value=1.0,
                        comment="Multi-agent conversation completed"
                    )
                    
                    print(f"Langfuse trace completed successfully")
                    return
                    
        except Exception as e:
            print(f"Langfuse setup failed: {e}")
    
    # Fallback: Execute without Langfuse
    await execute_graph_without_langfuse(message, config)

async def execute_graph_with_langfuse(message, config, langfuse_handler, observations, user_info):
    """Execute the graph with Langfuse monitoring"""
    final_response_msg = cl.Message(content="")
    agent_outputs = []
    tool_outputs = []
    
    # Prepare config for streaming (with Langfuse handler)
    stream_config = {
        "configurable": config.get("configurable", {}),
        "callbacks": [langfuse_handler]
    }
    
    async for chunk in graph.astream(
        {"messages": [("user", message.content)]},
        config=stream_config,
    ):
        for key, value in chunk.items():
            # Gather Agent Output
            if key == "gather_node":
                msg_content = process_message_content(value["messages"][0].content)
                if msg_content:
                    # Log gather agent response with nested observation
                    with langfuse_client.start_as_current_observation(
                        as_type="span",
                        name="gather_agent"
                    ) as gather_span:
                        gather_span.input = {"user_query": message.content}
                        gather_span.output = {"response": msg_content}
                    
                    await cl.Message(content=msg_content).send()
                    agent_outputs.append(("gather", msg_content))
            
            # Tool Agent Execution
            elif key == "tool_agent_node":
                msg = value["messages"][0]
                msg_content = process_message_content(msg.content)
                if msg_content:
                    # Log tool agent thinking
                    with langfuse_client.start_as_current_observation(
                        as_type="span",
                        name="tool_agent_planning"
                    ) as tool_agent_span:
                        tool_agent_span.input = {"task": "Plan tool execution"}
                        tool_agent_span.output = {"plan": msg_content}
                    
                    async with cl.Step(name="Travel Planner Thinking") as step:
                        step.output = "I'm planning which tools to use..."
            
            # Tool Outputs
            elif key == "tools_node" or key == "gather_tools_node":
                messages = value.get("messages", [])
                if not isinstance(messages, list):
                    messages = [messages]
                
                for msg in messages:
                    tool_name = getattr(msg, "name", "Tool")
                    tool_content = process_message_content(getattr(msg, "content", ""))
                    
                    if tool_content:
                        # Log each tool execution (NO parent_observation_id needed - it's automatic)
                        try:
                            with langfuse_client.start_as_current_observation(
                                as_type="span",
                                name=f"tool_{tool_name}"
                            ) as tool_span:
                                tool_span.input = {"tool": tool_name}
                                tool_span.output = {
                                    "result": tool_content[:500] + "..." 
                                    if len(tool_content) > 500 else tool_content
                                }
                                tool_span.metadata = {"tool_name": tool_name}
                        except Exception as e:
                            print(f"Failed to log tool {tool_name}: {e}")
                        
                        async with cl.Step(name=f"Tool: {tool_name}") as step:
                            step.output = tool_content
                        tool_outputs.append((tool_name, tool_content))
            
            # Final Response Agent
            elif key == "response_node":
                msg_content = process_message_content(value["messages"][0].content)
                if msg_content:
                    # Log response agent
                    with langfuse_client.start_as_current_observation(
                        as_type="span",
                        name="response_agent"
                    ) as response_span:
                        response_span.input = {
                            "agent_outputs": len(agent_outputs), 
                            "tool_outputs": len(tool_outputs)
                        }
                        response_span.output = {"final_response": msg_content}
                    
                    await final_response_msg.stream_token(msg_content)

    if final_response_msg.content:
        await final_response_msg.send()

async def execute_graph_without_langfuse(message, config):
    """Execute the graph without Langfuse monitoring"""
    final_response_msg = cl.Message(content="")
    
    async for chunk in graph.astream(
        {"messages": [("user", message.content)]},
        config=config,
    ):
        for key, value in chunk.items():
            # Gather Agent Output
            if key == "gather_node":
                msg_content = process_message_content(value["messages"][0].content)
                if msg_content:
                    await cl.Message(content=msg_content).send()
            
            # Tool Agent Execution
            elif key == "tool_agent_node":
                msg = value["messages"][0]
                msg_content = process_message_content(msg.content)
                if msg_content:
                    async with cl.Step(name="Travel Planner Thinking") as step:
                        step.output = "I'm planning which tools to use..."
            
            # Tool Outputs
            elif key == "tools_node" or key == "gather_tools_node":
                messages = value.get("messages", [])
                if not isinstance(messages, list):
                    messages = [messages]
                
                for msg in messages:
                    tool_name = getattr(msg, "name", "Tool")
                    tool_content = process_message_content(getattr(msg, "content", ""))
                    
                    if tool_content:
                        async with cl.Step(name=f"Tool: {tool_name}") as step:
                            step.output = tool_content
            
            # Final Response Agent
            elif key == "response_node":
                msg_content = process_message_content(value["messages"][0].content)
                if msg_content:
                    await final_response_msg.stream_token(msg_content)

    if final_response_msg.content:
        await final_response_msg.send()

@cl.on_chat_end
async def on_chat_end():
    """Flush Langfuse data when chat ends"""
    if is_langfuse_configured() and langfuse_client:
        try:
            langfuse_client.flush()
            print("Langfuse data flushed")
        except Exception as e:
            print(f"Failed to flush Langfuse: {e}")