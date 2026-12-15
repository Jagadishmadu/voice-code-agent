# Install the packages once, before the first run
# pip install -U langchain langchain-google-genai langgraph langchain-community langchain-experimental langchain-tavily python-dotenv rich

import contextlib
import io
import os
from pathlib import Path

import numpy as np
import sounddevice as sd
import soundfile as sf
import assemblyai as aai

from dotenv import load_dotenv
from langchain.agents.middleware import FilesystemFileSearchMiddleware
from langchain.chat_models import init_chat_model
from langchain.messages import HumanMessage, SystemMessage, ToolMessage
from langchain.tools import tool
from langchain_community.agent_toolkits import FileManagementToolkit
from langchain_community.tools import ShellTool
from langchain_tavily import TavilySearch
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from langgraph.types import Command, interrupt
from rich.console import Console
from rich.markup import escape
from rich.panel import Panel

load_dotenv()  # reads the keys from .env

WORKDIR = Path("my_project").resolve()      # the workspace: the only folder the agent works in
WORKDIR.mkdir(exist_ok=True)

model = init_chat_model("google_genai:gemini-3.5-flash-lite", api_key=os.getenv("GOOGLE_API_KEY"))

# ------------------------------------------------------------------ Part 1: the tools
read_file, write_file = FileManagementToolkit(
    root_dir=str(WORKDIR), selected_tools=["read_file", "write_file"]
).get_tools()
glob_search, grep_search = FilesystemFileSearchMiddleware(root_path=str(WORKDIR)).tools


@tool
def edit_file(file_path: str, old_text: str, new_text: str) -> str:
    """Replace old_text with new_text in a file. old_text must appear exactly once."""
    p = (WORKDIR / file_path).resolve()
    if not p.is_relative_to(WORKDIR):
        return f"Error: {file_path} is outside the workspace."
    if not p.is_file():
        return f"Error: {file_path} does not exist."
    content = p.read_text()
    count = content.count(old_text)
    if count != 1:
        return f"Error: old_text found {count} times in {file_path}; it must appear exactly once."
    p.write_text(content.replace(old_text, new_text))
    return f"Updated {file_path}."


os.chdir(WORKDIR)                           # ShellTool runs commands in the current folder
shell = ShellTool()                         # tool name: "terminal"
web_search = TavilySearch(max_results=5, tavily_api_key=os.getenv("TAVILY_API_KEY"))

# ------------------------------------------------------------------ Part 2: memory and permissions
CLAUDE_MD = WORKDIR / "CLAUDE.md"           # rules WE write for the agent
MEMORY_MD = WORKDIR / "MEMORY.md"           # notes the AGENT saves for itself


@tool
def save_memory(note: str) -> str:
    """Save one short note to remember in future conversations, like a preference or a correction from the user."""
    with MEMORY_MD.open("a") as f:
        f.write(f"- {note.strip()}\n")       # one line per memory
    return "Saved 1 memory."


TOOLS = [read_file, write_file, glob_search, grep_search, edit_file, shell, web_search, save_memory]

NEEDS_PERMISSION = {"write_file", "edit_file", "terminal", "tavily_search"}
ALLOWED_THIS_SESSION = set()                # what we allowed with "Yes, and don't ask again"


def permission_key(call):
    """A 'don't ask again' for terminal covers that exact command, not every command."""
    if call["name"] == "terminal":
        return ("terminal", str(call["args"].get("commands")))
    return (call["name"], None)


def needs_asking(call) -> bool:
    return call["name"] in NEEDS_PERMISSION and permission_key(call) not in ALLOWED_THIS_SESSION


# ------------------------------------------------------------------ Parts 1 and 2: the graph
def system_prompt() -> SystemMessage:
    """Our rules, plus CLAUDE.md and MEMORY.md. Read again before every LLM call."""
    rules = CLAUDE_MD.read_text() if CLAUDE_MD.exists() else "No rules yet."
    notes = MEMORY_MD.read_text() if MEMORY_MD.exists() else "No notes yet."
    return SystemMessage(content=f"""You are a coding agent like Claude Code. You work in {WORKDIR}.

Rules:
- glob_search and grep_search give paths that start with "/". Remove that "/" before you use the path with another file tool.
- When the user tells you a preference or corrects you, save it with save_memory.
- Don't save what is already in the code or in CLAUDE.md.

Project rules from CLAUDE.md:
{rules}

Your notes from MEMORY.md:
{notes}""")


def llm(state: MessagesState):
    """The LLM reads the system prompt and the conversation, and asks for a tool or replies."""
    model_with_tools = model.bind_tools(TOOLS)
    return {"messages": [model_with_tools.invoke([system_prompt()] + state["messages"])]}


def tools(state: MessagesState):
    """Run the tools the LLM asked for."""
    with contextlib.redirect_stdout(io.StringIO()):
        return ToolNode(TOOLS, handle_tool_errors=True).invoke(state)


def route(state: MessagesState):
    """No tool call means the task is done. Risky tool calls go to review first."""
    calls = state["messages"][-1].tool_calls
    if not calls:
        return END
    if any(needs_asking(c) for c in calls):
        return "human_review"
    return "tools"


def human_review(state: MessagesState):
    """Pause the graph, and ask us about the risky tool calls."""
    calls = state["messages"][-1].tool_calls
    answer = interrupt([{"tool": c["name"], "args": c["args"]} for c in calls if needs_asking(c)])
    if answer == "no":
        denied = [ToolMessage(content="The user said no, so this tool call was not run. Ask what to do instead.",
                              tool_call_id=c["id"]) for c in calls]
        return {"messages": denied}
    if answer == "always":
        for c in calls:
            if c["name"] in NEEDS_PERMISSION:
                ALLOWED_THIS_SESSION.add(permission_key(c))
    return {}


def record_voice():
    chunks = []
 
    def save_chunk(indata, frames, time, status):
        chunks.append(indata.copy())
 
    with sd.InputStream(samplerate=16000, channels=1, callback=save_chunk):
        console.input("[bold red]● Recording[/] Press Enter to stop ")
    sf.write("voice.wav", np.concatenate(chunks), 16000)
    return "voice.wav"
 
aai.settings.api_key = os.getenv("ASSEMBLYAI_API_KEY")
def speech_to_text(audio_path):
    transcript = aai.Transcriber().transcribe(audio_path)
    return transcript.text

def after_review(state: MessagesState):
    """After a 'no', the LLM reads the denial. Otherwise, the tools run."""
    if state["messages"][-1].type == "tool":
        return "llm"
    return "tools"


builder = StateGraph(MessagesState)
builder.add_node("llm", llm)
builder.add_node("human_review", human_review)
builder.add_node("tools", tools)
builder.add_edge(START, "llm")
builder.add_conditional_edges("llm", route, ["human_review", "tools", END])
builder.add_conditional_edges("human_review", after_review, ["tools", "llm"])
builder.add_edge("tools", "llm")          # tool results go back to the LLM: the loop
claude_code = builder.compile(checkpointer=InMemorySaver())

# ------------------------------------------------------------------ Part 3: the CLI
console = Console()


def show_messages(messages, already_shown):
    for m in messages[already_shown:]:
        if m.type == "ai":
            if m.text:
                console.print(f"\n:white_circle: {escape(m.text)}")
            for call in m.tool_calls:
                console.print(f"\n:green_circle: [bold]{call['name']}[/] {escape(str(call['args']))}")
        elif m.type == "tool":
            first_line = m.text.split("\n")[0]
            console.print(f"   [grey50]{escape(first_line)}[/]")
    return len(messages)


def ask_permission(calls):
    text = "\n".join(f"{c['tool']} {escape(str(c['args']))}" for c in calls)
    console.print(Panel(f"{text}\n\nDo you want to proceed?\n1. Yes\n2. Yes, and don't ask again\n3. No", title="Permission"))
    choice = console.input("Choose 1, 2, or 3: ")
    if choice == "1":
        return "yes"
    if choice == "2":
        return "always"
    return "no"


def chat():
    console.print(Panel.fit("Welcome to our Claude Code!\nType /exit to quit."))
    config = {"configurable": {"thread_id": "1"}}
    shown = 0
    while True:
        task = console.input("\n[bold]>[/] ")
        if task == "/exit":
            break

        if task == "/voice":
            task = speech_to_text(record_voice())
            console.print(f"[bold]You said:[/] {escape(task)}")


            
        result = claude_code.invoke({"messages": [HumanMessage(content=task)]}, config)
        shown = show_messages(result["messages"], shown)
        while "__interrupt__" in result:            # paused at human_review
            answer = ask_permission(result["__interrupt__"][0].value)
            result = claude_code.invoke(Command(resume=answer), config)
            shown = show_messages(result["messages"], shown)


chat()