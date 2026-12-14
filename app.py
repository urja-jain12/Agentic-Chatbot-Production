# from backend import chatbot, get_all_threads, ingest_rag_document

# from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage

# from langgraph.types import Command

# import streamlit as st
# import uuid
# import tempfile
# import os


# # Generate a unique thread ID for each new conversation
# def generate_thread_id():
#     return str(uuid.uuid4())


# # Add a new thread ID to the conversation list
# def add_thread(thread_id):

#     # Prevent the same thread from being added multiple times
#     if thread_id not in st.session_state["chat_threads"]:
#         st.session_state["chat_threads"].append(thread_id)


# # Create a completely new chat conversation
# def reset_chat():

#     # Generate and assign a new thread ID
#     st.session_state["thread_id"] = generate_thread_id()

#     # Clear the current chat messages from the UI
#     st.session_state["message_history"] = []

#     # ========================= HITL ADDED =========================
#     # Clear any pending human approval request
#     st.session_state["pending_hitl"] = None
#     # =============================================================

#     # Add the new thread to the conversation list
#     add_thread(st.session_state["thread_id"])


# # Load a previous conversation from the LangGraph checkpointer
# def load_conversation(thread_id):

#     # Get the saved state for the selected thread
#     state = chatbot.get_state(config={"configurable": {"thread_id": thread_id}})

#     # Return saved messages
#     # Return an empty list if no messages are available
#     return state.values.get("messages", [])

# def get_thread_title(thread_id):
#     messages = load_conversation(thread_id)

#     for message in messages:
#         if isinstance(message, HumanMessage):
#             title = str(message.content).strip()

#             if len(title) > 35:
#                 return title[:35].rsplit(" ", 1)[0] + "..."

#             return title or "New Chat"

#     return "New Chat"
# # ========================= HITL helper functions =========================


# def get_pending_interrupt(thread_id):
#     """
#     Return the first unresolved LangGraph interrupt for a thread.

#     Returns:
#         The pending Interrupt object, or None.
#     """

#     config = {"configurable": {"thread_id": thread_id}}

#     try:
#         # Read the current checkpoint state
#         state_snapshot = chatbot.get_state(config)

#         # Some LangGraph versions expose interrupts directly
#         direct_interrupts = getattr(state_snapshot, "interrupts", ()) or ()

#         if direct_interrupts:
#             return direct_interrupts[0]

#         # Other LangGraph versions store interrupts inside tasks
#         tasks = getattr(state_snapshot, "tasks", ()) or ()

#         for task in tasks:
#             task_interrupts = getattr(task, "interrupts", ()) or ()

#             if task_interrupts:
#                 return task_interrupts[0]

#     except Exception:
#         # A newly created thread may not have a checkpoint yet
#         return None

#     return None


# def save_pending_interrupt(thread_id, interrupt_object):
#     """
#     Save the pending interrupt information inside Streamlit state.
#     """

#     st.session_state["pending_hitl"] = {
#         "thread_id": thread_id,
#         "prompt": str(interrupt_object.value),
#     }


# def sync_pending_interrupt(thread_id):
#     """
#     Synchronize Streamlit HITL state with the LangGraph checkpoint.

#     This allows a pending approval request to reappear after:
#     - a Streamlit rerun
#     - a browser refresh
#     - switching between conversations
#     """

#     pending_interrupt = get_pending_interrupt(thread_id)

#     if pending_interrupt is not None:
#         save_pending_interrupt(thread_id, pending_interrupt)

#     else:
#         current_pending = st.session_state.get("pending_hitl")

#         if (
#             current_pending is not None
#             and current_pending.get("thread_id") == thread_id
#         ):
#             st.session_state["pending_hitl"] = None


# def resume_hitl_execution(decision):
#     """
#     Resume an interrupted LangGraph execution.

#     Args:
#         decision:
#             "yes" approves the stock purchase.
#             "no" rejects the stock purchase.
#     """

#     pending_hitl = st.session_state.get("pending_hitl")

#     if not pending_hitl:
#         st.warning("There is no pending action to approve or reject.")

#         return

#     # Get the thread that originally triggered the interrupt
#     interrupted_thread_id = pending_hitl["thread_id"]

#     # The same thread ID must be used when resuming
#     resume_config = {
#         "configurable": {"thread_id": interrupted_thread_id},
#         "metadata": {"thread_id": interrupted_thread_id},
#         "run_name": "hitl_resume_trace",
#     }

#     try:
#         # Display the resumed response
#         with st.chat_message("assistant"):
#             status_holder = {
#                 "box": st.status("🔄 Resuming the requested action...", expanded=True)
#             }

#             def resumed_ai_only_stream():

#                 # Resume the graph with the human decision
#                 for message_chunk, metadata in chatbot.stream(
#                     Command(resume=decision),
#                     config=resume_config,
#                     stream_mode="messages",
#                 ):
#                     # Update tool execution status
#                     if isinstance(message_chunk, ToolMessage):
#                         tool_name = getattr(message_chunk, "name", "tool")

#                         status_holder["box"].update(
#                             label=f"🔧 Using `{tool_name}` …",
#                             state="running",
#                             expanded=True,
#                         )

#                     # Stream only assistant-generated text
#                     if isinstance(message_chunk, AIMessage):
#                         if message_chunk.content:
#                             yield message_chunk.content

#             # Display the streamed final answer
#             resumed_ai_message = st.write_stream(resumed_ai_only_stream())

#             # Check whether another interrupt occurred
#             next_interrupt = get_pending_interrupt(interrupted_thread_id)

#             if next_interrupt is not None:
#                 save_pending_interrupt(interrupted_thread_id, next_interrupt)

#                 status_holder["box"].update(
#                     label="⚠️ Another approval is required",
#                     state="complete",
#                     expanded=False,
#                 )

#             else:
#                 # No more pending approval
#                 st.session_state["pending_hitl"] = None

#                 status_holder["box"].update(
#                     label="✅ Action completed", state="complete", expanded=False
#                 )

#         # Save the assistant response in Streamlit UI history
#         if resumed_ai_message:
#             st.session_state["message_history"].append(
#                 {"role": "assistant", "content": resumed_ai_message}
#             )

#         # Rerun so the response appears in normal chat order
#         st.rerun()

#     except Exception as error:
#         st.error(f"Could not resume the requested action: {error}")


# # ========================= Page configuration =========================

# st.set_page_config(page_title="Agentic Chatbot", page_icon="🤖")

# # Display the main application title
# st.title("Agentic Chatbot with LangGraph")


# # Create message_history when the app runs for the first time
# if "message_history" not in st.session_state:
#     st.session_state["message_history"] = []


# # Create a thread ID when the app runs for the first time
# if "thread_id" not in st.session_state:
#     st.session_state["thread_id"] = generate_thread_id()


# # Create a list for storing all conversation thread IDs
# if "chat_threads" not in st.session_state:
#     st.session_state["chat_threads"] = get_all_threads()


# # ========================= HITL ADDED =========================

# # Store the currently pending human approval request
# if "pending_hitl" not in st.session_state:
#     st.session_state["pending_hitl"] = None

# # =============================================================


# # Add the current thread to the conversation list
# add_thread(st.session_state["thread_id"])


# # ========================= HITL ADDED =========================

# # Recover pending approval after page refresh or rerun
# sync_pending_interrupt(st.session_state["thread_id"])

# # =============================================================


# # ========================= Sidebar threading feature =========================

# # Display the sidebar title
# st.sidebar.title("My Conversations")


# # Create a button for starting a new conversation
# if st.sidebar.button("New Chat"):
#     # Reset the current chat and create a new thread
#     reset_chat()

#     # Rerun the Streamlit app to update the interface
#     st.rerun()


# # Display all conversation threads in reverse order
# # This shows the newest conversation first
# for thread_id in st.session_state["chat_threads"][::-1]:
#     # Create one sidebar button for every conversation
#     if st.sidebar.button(str(thread_id), key=thread_id):
#         # Set the selected thread as the current thread
#         st.session_state["thread_id"] = thread_id

#         # Load the messages saved under the selected thread
#         messages = load_conversation(thread_id)

#         # Temporary list for converting LangChain messages
#         # into Streamlit's required message format
#         temp_messages = []

#         # Loop through all saved messages
#         for message in messages:
#             # Check whether the message was sent by the user
#             if isinstance(message, HumanMessage):
#                 role = "user"

#             # Check whether the message was sent by the AI
#             elif isinstance(message, AIMessage):
#                 role = "assistant"

#             # Ignore other message types, such as ToolMessage
#             else:
#                 continue

#             # Convert the LangChain message into a dictionary
#             temp_messages.append({"role": role, "content": message.content})

#         # Replace the current UI history with the selected conversation
#         st.session_state["message_history"] = temp_messages

#         # ========================= HITL ADDED =========================

#         # Restore any pending approval for this conversation
#         sync_pending_interrupt(thread_id)

#         # =============================================================

#         # Rerun the application to display the loaded messages
#         st.rerun()


# # ========================= Main chat interface =========================

# # Display all messages from the currently selected conversation
# for message in st.session_state["message_history"]:
#     # Create either a user chat bubble or assistant chat bubble
#     with st.chat_message(message["role"]):
#         # Display the message content
#         st.text(message["content"])


# # ========================= HITL approval interface =========================

# # Get the currently pending approval request
# pending_hitl = st.session_state.get("pending_hitl")

# # Check whether the pending approval belongs to
# # the currently selected conversation
# current_thread_has_pending_hitl = (
#     pending_hitl is not None
#     and pending_hitl.get("thread_id") == st.session_state["thread_id"]
# )


# # Display approval controls
# if current_thread_has_pending_hitl:
#     st.warning(f"🧑 Human approval required\n\n{pending_hitl['prompt']}")

#     approve_column, reject_column = st.columns(2)

#     # Approve button
#     with approve_column:
#         if st.button(
#             "✅ Approve Purchase",
#             key=f"approve_{st.session_state['thread_id']}",
#             type="primary",
#             use_container_width=True,
#         ):
#             # Send "yes" back to interrupt()
#             resume_hitl_execution("yes")

#     # Reject button
#     with reject_column:
#         if st.button(
#             "❌ Reject Purchase",
#             key=f"reject_{st.session_state['thread_id']}",
#             use_container_width=True,
#         ):
#             # Send "no" back to interrupt()
#             resume_hitl_execution("no")


# # ========================= Fixed chat input with PDF upload =========================

# # Keep st.chat_input directly in the main body.
# # This keeps it fixed at the bottom of the screen.
# #
# # accept_file=True adds the attachment button inside the chat input.
# # file_type=["pdf"] allows PDF files only.
# submission = st.chat_input(
#     "Type here",
#     accept_file=True,
#     file_type=["pdf"],
#     # Disable input while waiting for human approval
#     disabled=current_thread_has_pending_hitl,
# )


# # Default user input value
# user_input = None


# # Process the submitted text and PDF
# if submission:
#     # Get the text entered by the user
#     user_input = submission.text

#     # Get the uploaded files
#     # This is always a list when accept_file is enabled
#     uploaded_files = submission.files

#     # Process the uploaded PDF if one was attached
#     if uploaded_files:
#         uploaded_pdf = uploaded_files[0]

#         # Store the temporary file path
#         temporary_file_path = None

#         try:
#             # Save the uploaded PDF as a temporary local file
#             with tempfile.NamedTemporaryFile(
#                 delete=False, suffix=".pdf"
#             ) as temporary_file:
#                 temporary_file.write(uploaded_pdf.getvalue())

#                 temporary_file_path = temporary_file.name

#             # Call the existing backend RAG ingestion function
#             with st.spinner(f"Processing {uploaded_pdf.name}..."):
#                 ingest_rag_document(temporary_file_path)

#             # Display PDF processing confirmation
#             st.toast(f"{uploaded_pdf.name} processed successfully.", icon="✅")

#         except Exception as error:
#             # Display PDF processing error
#             st.error(f"PDF processing failed: {error}")

#         finally:
#             # Delete the temporary PDF after indexing
#             if temporary_file_path and os.path.exists(temporary_file_path):
#                 os.remove(temporary_file_path)


# # Run this block after the user submits a text message
# if user_input:
#     # Save the user's message in Streamlit session state
#     st.session_state["message_history"].append({"role": "user", "content": user_input})

#     # Display the user's message in the chat interface
#     with st.chat_message("user"):
#         st.text(user_input)

#     # Pass the current thread ID to LangGraph
#     # LangGraph uses this ID to save and retrieve conversation memory
#     CONFIG = {
#         "configurable": {"thread_id": st.session_state["thread_id"]},
#         "metadata": {"thread_id": st.session_state["thread_id"]},
#         "run_name": "chat_trace",
#     }

#     # Assistant streaming block
#     with st.chat_message("assistant"):
#         # Use a mutable holder so the generator can set/modify it
#         status_holder = {"box": None}

#         def ai_only_stream():

#             for message_chunk, metadata in chatbot.stream(
#                 {"messages": [HumanMessage(content=user_input)]},
#                 config=CONFIG,
#                 stream_mode="messages",
#             ):
#                 # Lazily create & update the SAME status container
#                 # when any tool runs
#                 if isinstance(message_chunk, ToolMessage):
#                     tool_name = getattr(message_chunk, "name", "tool")

#                     if status_holder["box"] is None:
#                         status_holder["box"] = st.status(
#                             f"🔧 Using `{tool_name}` …", expanded=True
#                         )

#                     else:
#                         status_holder["box"].update(
#                             label=f"🔧 Using `{tool_name}` …",
#                             state="running",
#                             expanded=True,
#                         )

#                 # Stream ONLY assistant tokens
#                 if isinstance(message_chunk, AIMessage):
#                     yield message_chunk.content

#             # ========================= HITL ADDED =========================

#             # interrupt() pauses the graph without returning
#             # a completed ToolMessage.
#             #
#             # Inspect the saved checkpoint after streaming ends.
#             pending_interrupt = get_pending_interrupt(st.session_state["thread_id"])

#             if pending_interrupt is not None:
#                 # Save the interrupt for displaying approval buttons
#                 save_pending_interrupt(st.session_state["thread_id"], pending_interrupt)

#                 yield (
#                     "\n\n⚠️ This stock purchase requires your approval. "
#                     "Use the Approve Purchase or Reject Purchase "
#                     "button below."
#                 )

#             # =============================================================

#         ai_message = st.write_stream(ai_only_stream())

#         # Finalize only if a tool was actually used
#         if status_holder["box"] is not None:
#             # Check whether execution is waiting for approval
#             if get_pending_interrupt(st.session_state["thread_id"]) is not None:
#                 status_holder["box"].update(
#                     label="⏸️ Waiting for human approval",
#                     state="complete",
#                     expanded=False,
#                 )

#             else:
#                 status_holder["box"].update(
#                     label="✅ Tool finished", state="complete", expanded=False
#                 )

#     # Save the complete assistant response in Streamlit session state
#     st.session_state["message_history"].append(
#         {"role": "assistant", "content": ai_message}
#     )

#     # ========================= HITL ADDED =========================

#     # Approval controls are rendered earlier in the script.
#     # Rerun so they appear immediately after interrupt().
#     if (
#         st.session_state.get("pending_hitl") is not None
#         and st.session_state["pending_hitl"].get("thread_id")
#         == st.session_state["thread_id"]
#     ):
#         st.rerun()

#     # =============================================================

from backend import chatbot, get_all_threads, ingest_rag_document

from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from langgraph.types import Command

import streamlit as st
import uuid
import tempfile
import os


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Agentic AI",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# CUSTOM DARK THEME
# ============================================================

st.markdown(
    """
<style>

/* Main application */
.stApp {
    background: #191a20;
    color: #f3f4f6;
}

/* Main content width */
.block-container {
    max-width: 1100px;
    padding-top: 2rem;
    padding-bottom: 2rem;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: #22232b;
    border-right: 1px solid #30313b;
}

[data-testid="stSidebar"] > div:first-child {
    padding-top: 1.5rem;
}

/* Sidebar headings */
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: #f3f4f6;
}

/* Buttons */
.stButton > button {
    border-radius: 10px;
    border: 1px solid #363744;
    background: #252630;
    color: #e5e7eb;
    transition: all 0.2s ease;
}

.stButton > button:hover {
    border-color: #6478ff;
    color: white;
    background: #303246;
}

/* Primary button */
.stButton > button[kind="primary"] {
    background: linear-gradient(110deg, #5268ed, #3478ff);
    border: none;
    color: white;
}

/* Chat messages */
[data-testid="stChatMessage"] {
    background: #22232b;
    border: 1px solid #30313b;
    border-radius: 14px;
    padding: 1rem;
    margin-bottom: 12px;
}

/* Chat input */
[data-testid="stChatInput"] {
    background: #22232b;
    border: 1px solid #414354;
    border-radius: 14px;
}

[data-testid="stChatInput"]:focus-within {
    border-color: #6478ff;
}

/* Text inputs */
.stTextInput input {
    background: #252630;
    color: white;
    border-radius: 10px;
}

/* Status container */
[data-testid="stStatusWidget"] {
    background: #252630;
    border: 1px solid #363744;
    border-radius: 12px;
}

/* Welcome section */
.welcome-card {
    background: linear-gradient(
        120deg,
        #343477 0%,
        #252e65 48%,
        #075b83 100%
    );
    border: 1px solid #4659a0;
    border-radius: 18px;
    padding: 35px 25px;
    text-align: center;
    margin: 20px 0 25px 0;
}

.welcome-card h2 {
    color: white;
    font-size: 29px;
    margin-bottom: 10px;
}

.welcome-card p {
    color: #d1d5e8;
    font-size: 15px;
    margin-bottom: 0;
}

/* Prompt cards */
.prompt-card {
    background: #22232b;
    border: 1px solid #343541;
    border-radius: 12px;
    padding: 17px;
    min-height: 105px;
}

.prompt-card h4 {
    color: #f3f4f6;
    font-size: 15px;
    margin-bottom: 7px;
}

.prompt-card p {
    color: #a5a6b2;
    font-size: 13px;
    margin-bottom: 0;
}

/* Small muted text */
.muted {
    color: #9ca3af;
    font-size: 13px;
}

/* Divider */
hr {
    border-color: #343541;
}

/* File uploader */
[data-testid="stFileUploader"] {
    background: #22232b;
    border-radius: 12px;
}

/* Alerts */
.stAlert {
    border-radius: 12px;
}

</style>
""",
    unsafe_allow_html=True,
)


# ============================================================
# THREAD MANAGEMENT
# ============================================================


def generate_thread_id():
    return str(uuid.uuid4())


def add_thread(thread_id):
    if thread_id not in st.session_state["chat_threads"]:
        st.session_state["chat_threads"].append(thread_id)


def reset_chat():
    st.session_state["thread_id"] = generate_thread_id()
    st.session_state["message_history"] = []
    st.session_state["pending_hitl"] = None

    add_thread(st.session_state["thread_id"])


def load_conversation(thread_id):
    state = chatbot.get_state(config={"configurable": {"thread_id": thread_id}})

    return state.values.get("messages", [])


def get_thread_title(thread_id):
    try:
        messages = load_conversation(thread_id)

        for message in messages:
            if isinstance(message, HumanMessage):
                content = message.content

                if not isinstance(content, str):
                    content = str(content)

                title = " ".join(content.split())

                if len(title) > 38:
                    return title[:38].rsplit(" ", 1)[0] + "..."

                return title or "New Chat"

    except Exception:
        pass

    return "New Chat"


# ============================================================
# HUMAN-IN-THE-LOOP FUNCTIONS
# ============================================================


def get_pending_interrupt(thread_id):

    config = {"configurable": {"thread_id": thread_id}}

    try:
        state_snapshot = chatbot.get_state(config)

        direct_interrupts = getattr(state_snapshot, "interrupts", ()) or ()

        if direct_interrupts:
            return direct_interrupts[0]

        tasks = getattr(state_snapshot, "tasks", ()) or ()

        for task in tasks:
            task_interrupts = getattr(task, "interrupts", ()) or ()

            if task_interrupts:
                return task_interrupts[0]

    except Exception:
        return None

    return None


def save_pending_interrupt(thread_id, interrupt_object):

    st.session_state["pending_hitl"] = {
        "thread_id": thread_id,
        "prompt": str(interrupt_object.value),
    }


def sync_pending_interrupt(thread_id):

    pending_interrupt = get_pending_interrupt(thread_id)

    if pending_interrupt is not None:
        save_pending_interrupt(thread_id, pending_interrupt)

    else:
        current_pending = st.session_state.get("pending_hitl")

        if (
            current_pending is not None
            and current_pending.get("thread_id") == thread_id
        ):
            st.session_state["pending_hitl"] = None


def resume_hitl_execution(decision):

    pending_hitl = st.session_state.get("pending_hitl")

    if not pending_hitl:
        st.warning("There is no pending action to approve or reject.")
        return

    interrupted_thread_id = pending_hitl["thread_id"]

    resume_config = {
        "configurable": {"thread_id": interrupted_thread_id},
        "metadata": {"thread_id": interrupted_thread_id},
        "run_name": "hitl_resume_trace",
    }

    try:
        with st.chat_message("assistant"):
            status_box = st.status("Resuming requested action...", expanded=True)

            def resumed_ai_stream():

                for message_chunk, metadata in chatbot.stream(
                    Command(resume=decision),
                    config=resume_config,
                    stream_mode="messages",
                ):
                    if isinstance(message_chunk, ToolMessage):
                        tool_name = getattr(message_chunk, "name", "tool")

                        status_box.update(
                            label=f"Using {tool_name}...",
                            state="running",
                            expanded=True,
                        )

                    if isinstance(message_chunk, AIMessage):
                        if message_chunk.content:
                            yield message_chunk.content

            resumed_message = st.write_stream(resumed_ai_stream())

            next_interrupt = get_pending_interrupt(interrupted_thread_id)

            if next_interrupt is not None:
                save_pending_interrupt(interrupted_thread_id, next_interrupt)

                status_box.update(
                    label="Another approval is required",
                    state="complete",
                    expanded=False,
                )

            else:
                st.session_state["pending_hitl"] = None

                status_box.update(
                    label="Action completed", state="complete", expanded=False
                )

        if resumed_message:
            st.session_state["message_history"].append(
                {"role": "assistant", "content": resumed_message}
            )

        st.rerun()

    except Exception as error:
        st.error(f"Could not resume action: {error}")


# ============================================================
# SESSION STATE INITIALIZATION
# ============================================================

if "message_history" not in st.session_state:
    st.session_state["message_history"] = []

if "thread_id" not in st.session_state:
    st.session_state["thread_id"] = generate_thread_id()

if "chat_threads" not in st.session_state:
    st.session_state["chat_threads"] = get_all_threads()

if "pending_hitl" not in st.session_state:
    st.session_state["pending_hitl"] = None

add_thread(st.session_state["thread_id"])

sync_pending_interrupt(st.session_state["thread_id"])


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:
    st.markdown(
        """
        <div style="padding: 5px 0 20px 0;">
            <div style="font-size:25px; font-weight:700;">
                🔷 Agentic AI
            </div>
            <div class="muted">
                Intelligent AI workspace
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button("＋  New Chat", type="primary", use_container_width=True):
        reset_chat()
        st.rerun()

    st.markdown("---")

    st.markdown("### Your Conversations")

    if not st.session_state["chat_threads"]:
        st.caption("No conversations yet.")

    for thread_id in st.session_state["chat_threads"][::-1]:
        thread_title = get_thread_title(thread_id)

        is_current = thread_id == st.session_state["thread_id"]

        button_label = f"●  {thread_title}" if is_current else f"   {thread_title}"

        if st.button(button_label, key=f"thread_{thread_id}", use_container_width=True):
            st.session_state["thread_id"] = thread_id

            messages = load_conversation(thread_id)

            temp_messages = []

            for message in messages:
                if isinstance(message, HumanMessage):
                    role = "user"

                elif isinstance(message, AIMessage):
                    role = "assistant"

                else:
                    continue

                temp_messages.append({"role": role, "content": message.content})

            st.session_state["message_history"] = temp_messages

            sync_pending_interrupt(thread_id)

            st.rerun()

    st.markdown("---")

    st.markdown(
        """
        <div class="muted">
            Powered by LangGraph · Groq · Jina · FAISS
        </div>
        """,
        unsafe_allow_html=True,
    )


# ============================================================
# MAIN HEADER
# ============================================================

header_col, info_col = st.columns([5, 1])

with header_col:
    st.markdown(
        """
        <div>
            <h1 style="font-size:28px; margin-bottom:2px;">
                Chat with AI
            </h1>
            <p class="muted">
                A smarter way to chat, search, and explore ideas.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

with info_col:
    st.markdown(
        """
        <div style="text-align:right; padding-top:15px;">
            <span style="color:#8b9cff;">●</span>
            <span class="muted">AI Ready</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ============================================================
# WELCOME SCREEN
# ============================================================

if not st.session_state["message_history"]:
    st.markdown(
        """
        <div class="welcome-card">
            <div style="font-size:38px;">✦</div>
            <h2>Your AI workspace</h2>
            <p>
                Ask questions, search the web, analyze documents,
                or get help with everyday tasks.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("### Explore what you can do")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown(
            """
            <div class="prompt-card">
                <h4>💡 Research</h4>
                <p>Explore topics and find useful information.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col2:
        st.markdown(
            """
            <div class="prompt-card">
                <h4>📄 Documents</h4>
                <p>Upload PDFs and ask questions about them.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col3:
        st.markdown(
            """
            <div class="prompt-card">
                <h4>⚡ Productivity</h4>
                <p>Calculate, analyze and solve problems.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ============================================================
# DISPLAY CHAT HISTORY
# ============================================================

for message in st.session_state["message_history"]:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# ============================================================
# HITL APPROVAL INTERFACE
# ============================================================

pending_hitl = st.session_state.get("pending_hitl")

current_thread_has_pending_hitl = (
    pending_hitl is not None
    and pending_hitl.get("thread_id") == st.session_state["thread_id"]
)

if current_thread_has_pending_hitl:
    st.warning(f"Human approval required\n\n{pending_hitl['prompt']}")

    approve_col, reject_col = st.columns(2)

    with approve_col:
        if st.button(
            "Approve Purchase",
            key=f"approve_{st.session_state['thread_id']}",
            type="primary",
            use_container_width=True,
        ):
            resume_hitl_execution("yes")

    with reject_col:
        if st.button(
            "Reject Purchase",
            key=f"reject_{st.session_state['thread_id']}",
            use_container_width=True,
        ):
            resume_hitl_execution("no")


# ============================================================
# CHAT INPUT WITH PDF UPLOAD
# ============================================================

submission = st.chat_input(
    "Ask anything...",
    accept_file=True,
    file_type=["pdf"],
    disabled=current_thread_has_pending_hitl,
)


# ============================================================
# PROCESS USER SUBMISSION
# ============================================================

if submission:
    user_input = submission.text or ""
    uploaded_files = submission.files

    # --------------------------------------------------------
    # PDF INGESTION
    # --------------------------------------------------------

    if uploaded_files:
        uploaded_pdf = uploaded_files[0]
        temporary_file_path = None

        try:
            with tempfile.NamedTemporaryFile(
                delete=False, suffix=".pdf"
            ) as temporary_file:
                temporary_file.write(uploaded_pdf.getvalue())
                temporary_file_path = temporary_file.name

            with st.spinner(f"Processing {uploaded_pdf.name}..."):
                ingest_rag_document(temporary_file_path)

            st.toast(f"{uploaded_pdf.name} processed successfully.", icon="✅")

        except Exception as error:
            st.error(f"PDF processing failed: {error}")

        finally:
            if temporary_file_path and os.path.exists(temporary_file_path):
                os.remove(temporary_file_path)

    # --------------------------------------------------------
    # CHAT EXECUTION
    # --------------------------------------------------------

    if user_input:
        st.session_state["message_history"].append(
            {"role": "user", "content": user_input}
        )

        with st.chat_message("user"):
            st.markdown(user_input)

        CONFIG = {
            "configurable": {"thread_id": st.session_state["thread_id"]},
            "metadata": {"thread_id": st.session_state["thread_id"]},
            "run_name": "chat_trace",
        }

        with st.chat_message("assistant"):
            status_holder = {"box": None}

            def ai_only_stream():

                for message_chunk, metadata in chatbot.stream(
                    {"messages": [HumanMessage(content=user_input)]},
                    config=CONFIG,
                    stream_mode="messages",
                ):
                    # Tool execution visibility
                    if isinstance(message_chunk, ToolMessage):
                        tool_name = getattr(message_chunk, "name", "tool")

                        if status_holder["box"] is None:
                            status_holder["box"] = st.status(
                                f"Using {tool_name}...", expanded=True
                            )

                        else:
                            status_holder["box"].update(
                                label=f"Using {tool_name}...",
                                state="running",
                                expanded=True,
                            )

                    # Stream assistant response
                    if isinstance(message_chunk, AIMessage):
                        if message_chunk.content:
                            yield message_chunk.content

                # Check for pending HITL interruption
                pending_interrupt = get_pending_interrupt(st.session_state["thread_id"])

                if pending_interrupt is not None:
                    save_pending_interrupt(
                        st.session_state["thread_id"], pending_interrupt
                    )

                    yield (
                        "\n\n⚠️ This action requires your approval. "
                        "Use the Approve or Reject button below."
                    )

            ai_message = st.write_stream(ai_only_stream())

            # Update tool status
            if status_holder["box"] is not None:
                if get_pending_interrupt(st.session_state["thread_id"]) is not None:
                    status_holder["box"].update(
                        label="Waiting for human approval",
                        state="complete",
                        expanded=False,
                    )

                else:
                    status_holder["box"].update(
                        label="Tool execution completed",
                        state="complete",
                        expanded=False,
                    )

        # Save assistant response
        st.session_state["message_history"].append(
            {"role": "assistant", "content": ai_message}
        )

        # Rerun to display HITL approval controls
        if (
            st.session_state.get("pending_hitl") is not None
            and st.session_state["pending_hitl"].get("thread_id")
            == st.session_state["thread_id"]
        ):
            st.rerun()
