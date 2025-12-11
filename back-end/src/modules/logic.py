from typing import Annotated, Literal, TypedDict
from langchain_core.messages import AnyMessage, HumanMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver

from src.modules.agents import get_gather_agent, get_tool_agent, get_response_agent
from src.utils.map_handler import open_map, render_map_from_json

# 1. Define State
class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]

# 2. Initialize Agents & Tools
gather_model, gather_system_prompt, gather_tools = get_gather_agent()
tool_model, tool_system_prompt, tool_tools = get_tool_agent()
response_model, response_system_prompt = get_response_agent()

# 3. Define Nodes

def gather_node(state: AgentState):
    """
    Gather Agent: Asks questions to the user.
    """
    messages = state["messages"]
    # Prepend system prompt if not present or just let the model handle it.
    messages_with_prompt = [{"role": "system", "content": gather_system_prompt}] + messages
    response = gather_model.invoke(messages_with_prompt)
    return {"messages": [response]}

def tool_agent_node(state: AgentState):
    """
    Tool Agent: Executes tools based on gathered info.
    """
    messages = state["messages"]
    
    # Inject instructions to ensure Tool Agent acts
    instructions = HumanMessage(content="The requirements have been gathered. Please use your tools to fetch the necessary information (weather, travel times, recommendations) to build the itinerary.")
    messages_with_context = messages + [instructions]
    
    messages_with_prompt = [{"role": "system", "content": tool_system_prompt}] + messages_with_context
    response = tool_model.invoke(messages_with_prompt)
    return {"messages": [response]}

async def response_node(state: AgentState):
    """
    Response Agent: Formats the final itinerary.
    """
    await open_map()
    messages = state["messages"]

    # Iterate backwards to find the last tool output that might have route info
    for i in range(len(messages) - 1, -1, -1):
        msg = messages[i]
        # Check if it's a ToolMessage (output from a tool)
        if hasattr(msg, "tool_call_id") and msg.tool_call_id: # LangChain ToolMessage usually has tool_call_id
             # We can also check type, but checking attribute is safer if imports vary
             # Try to render. If it returns True, we found a valid route and can stop.
             if await render_map_from_json(msg.content):
                 break
    
    # Inject instruction to trigger final response generation
    instructions = HumanMessage(content="Excellent. Now please analyze the tool outputs above (weather, location details, etc) and generate the complete final itinerary formatted exactly as requested.")
    messages_with_context = messages + [instructions]
    
    messages_with_prompt = [{"role": "system", "content": response_system_prompt}] + messages_with_context
    response = await response_model.ainvoke(messages_with_prompt)
    return {"messages": [response]}

# Tool Nodes
gather_tools_node = ToolNode(gather_tools)
tools_node = ToolNode(tool_tools)

# 4. Define Routing Logic

def gather_router(state: AgentState) -> Literal["gather_tools_node", "__end__"]:
    # This is standard tool condition, but we want to know if we should end the turn?
    # In LangGraph, we typically loop until we stop.
    # For the Gather Agent:
    # If it calls a tool -> gather_tools_node
    # If it responds with text -> END (return to user)
    
    # Check the last message
    messages = state["messages"]
    last_message = messages[-1]
    
    if last_message.tool_calls:
        return "gather_tools_node"
    return END

def gather_tools_router(state: AgentState) -> Literal["tool_agent_node", "gather_node"]:
    """
    After gather tools execute:
    - If 'submit_requirements' was called, switch to Tool Agent.
    - Otherwise, go back to Gather Agent.
    """
    messages = state["messages"]
    
    # Iterate backwards to find the last AIMessage with tool calls
    for i in range(len(messages) - 1, -1, -1):
        message = messages[i]
        if hasattr(message, "tool_calls") and message.tool_calls:
            for tool_call in message.tool_calls:
                if tool_call["name"] == "submit_requirements":
                    return "tool_agent_node"
            # If we found tool calls but not submit_requirements, it means it's another tool.
            # We assume we only care about the latest tool call block.
            break
                    
    return "gather_node"

def tool_agent_router(state: AgentState) -> Literal["tools_node", "response_node"]:
    messages = state["messages"]
    last_message = messages[-1]
    
    if last_message.tool_calls:
        return "tools_node"
    # If no tool calls, assume we are ready for final response? 
    # Or does the tool agent output the plan?
    # The user instruction: "then the tools agent to gather information from tools and then the final agent to create the itenerary"
    # So Tool Agent gathers info. Once it stops calling tools, it likely has the info.
    # We then pass to Response Agent to format it.
    return "response_node"

# 5. Build Graph
workflow = StateGraph(AgentState)

workflow.add_node("gather_node", gather_node)
workflow.add_node("gather_tools_node", gather_tools_node)
workflow.add_node("tool_agent_node", tool_agent_node)
workflow.add_node("tools_node", tools_node)
workflow.add_node("response_node", response_node)

# Edges
workflow.add_edge(START, "gather_node")

# Gather Loop
workflow.add_conditional_edges(
    "gather_node",
    gather_router,
    {
        "gather_tools_node": "gather_tools_node",
        END: END
    }
)

workflow.add_conditional_edges(
    "gather_tools_node",
    gather_tools_router,
    {
        "tool_agent_node": "tool_agent_node",
        "gather_node": "gather_node"
    }
)

# Tool Agent Loop
workflow.add_conditional_edges(
    "tool_agent_node",
    tool_agent_router,
    {
        "tools_node": "tools_node",
        "response_node": "response_node"
    }
)

workflow.add_edge("tools_node", "tool_agent_node")

# Response
workflow.add_edge("response_node", END)

# Initialize memory for persistence
memory = MemorySaver()

graph = workflow.compile(checkpointer=memory)
