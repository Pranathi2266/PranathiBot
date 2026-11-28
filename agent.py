import re

from database import save_user_memory, get_user_memories
import os
from typing import TypedDict, Annotated, Iterator

from dotenv import load_dotenv

from langchain_core.messages import (
    BaseMessage,
    HumanMessage,
    AIMessage,
    SystemMessage,
)

from langchain_groq import ChatGroq

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.sqlite import SqliteSaver
from langchain_core.messages import trim_messages
from tools import make_tools


load_dotenv()


# Checkpoint database location
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

CHECKPOINT_DB = os.path.join(
    DATA_DIR,
    "langgraph_checkpoints.sqlite"
)


class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

def extract_and_save_memory(user_message: str):

    # Detect explicitly shared names
    patterns = [
        r"\bmy name is\s+([A-Za-z][A-Za-z'-]{1,30})",
        r"\bcall me\s+([A-Za-z][A-Za-z'-]{1,30})",
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            user_message,
            re.IGNORECASE
        )

        if match:
            name = match.group(1).strip()

            save_user_memory(
                f"User's name is {name}."
            )

            print("User memory saved:", name)
            break
def create_agent(thread_id: str, checkpointer):

    llm = ChatGroq(
        model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
        temperature=0.3,
        api_key=os.getenv("GROQ_API_KEY"),
    )

    tools = make_tools(thread_id)
    llm_with_tools = llm.bind_tools(tools)

    def chatbot(state: ChatState):

                # Retrieve global user memories
        user_memories = get_user_memories()

        memory_context = ""

        if user_memories:
            memory_context = (
                "\n\nInformation remembered about the user:\n"
                + "\n".join(
                    f"- {memory}"
                    for memory in user_memories
                )
            )

        system_message = SystemMessage(
            content=(
                "You are PranathiBot, a helpful AI assistant. "
                "Answer clearly and accurately. "
                "Use available tools whenever required. "
                "When documents are uploaded, use document search "
                "to answer questions based on them. "
                "Use the remembered user information when relevant. "
                "Do not invent personal information."
                + memory_context
            )
        )

        # Approximate token counter (no transformers required)
        def approximate_token_count(messages):
            return sum(
                max(1, len(str(message)) // 4)
                for message in messages
            )

        # Keep recent conversation context
        recent_messages = trim_messages(
            state["messages"],
            max_tokens=3500,
            token_counter=approximate_token_count,
            strategy="last",
            allow_partial=False,
            start_on="human",
        )

        messages = [system_message] + recent_messages

        response = None

        # Stream response from Groq
        for chunk in llm_with_tools.stream(messages):

            if response is None:
                response = chunk
            else:
                response = response + chunk

        return {"messages": [response]}

    # Create LangGraph workflow
    workflow = StateGraph(ChatState)

    workflow.add_node("chatbot", chatbot)
    workflow.add_node("tools", ToolNode(tools))

    workflow.add_edge(START, "chatbot")

    workflow.add_conditional_edges(
        "chatbot",
        tools_condition,
        {
            "tools": "tools",
            END: END,
        },
    )

    workflow.add_edge("tools", "chatbot")

    return workflow.compile(checkpointer=checkpointer)


def prepare_messages(graph, config, history, user_message):

    previous_state = graph.get_state(config)

    if previous_state.values.get("messages"):

        messages = [
            HumanMessage(content=user_message)
        ]

    else:

        messages = []

        for item in history:

            if item["role"] == "user":
                messages.append(
                    HumanMessage(content=item["content"])
                )

            elif item["role"] == "assistant":
                messages.append(
                    AIMessage(content=item["content"])
                )

        messages.append(
            HumanMessage(content=user_message)
        )

    return messages


def extract_text(content):

    if isinstance(content, str):
        return content

    if isinstance(content, list):

        text_parts = []

        for block in content:

            if isinstance(block, dict):

                if block.get("type") == "text":
                    text_parts.append(block.get("text", ""))

            elif isinstance(block, str):
                text_parts.append(block)

        return "".join(text_parts)

    return ""


def run_agent_stream(
    thread_id: str,
    history: list,
    user_message: str
) -> Iterator[str]:

       # Detect and save useful personal information
    extract_and_save_memory(user_message)
    # Open persistent SQLite checkpoint database
    with SqliteSaver.from_conn_string(CHECKPOINT_DB) as checkpointer:

        graph = create_agent(thread_id, checkpointer)

        config = {
            "configurable": {
                "thread_id": thread_id
            }
        }

        messages = prepare_messages(
            graph,
            config,
            history,
            user_message
        )

        # Stream messages from LangGraph
        for message, metadata in graph.stream(
            {"messages": messages},
            config=config,
            stream_mode="messages"
        ):

            # Only display chatbot text, not tool output
            if metadata.get("langgraph_node") != "chatbot":
                continue

            content = getattr(message, "content", "")

            text = extract_text(content)

            if text:
                yield text


def run_agent(thread_id, history, user_message):

    # Existing non-streaming function retained for compatibility
    response_parts = []

    for chunk in run_agent_stream(
        thread_id,
        history,
        user_message
    ):
        response_parts.append(chunk)

    return "".join(response_parts)
