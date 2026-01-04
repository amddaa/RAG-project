"""
RAG Grant Proposal Creator - Pro Workflow UI

Split-screen layout with:
- Left: Live Agent Feed (Command Center)
- Right: Live Document Preview

Human-in-the-Loop integration for requirements gathering.
No wizard stepper - focus on content.
"""
import streamlit as st
import time
from typing import Optional
from langchain_core.messages import HumanMessage, AIMessage
import base64
from utils.pdf_generator import convert_markdown_to_pdf_bytes

from graph.workflow import create_grant_graph
from state.grant_state import create_initial_state
from rag.pdf_reader import extract_pdf_text
from utils.progress import set_progress_callback, clear_progress_callback


# =============================================================================
# EXAMPLE GRANT: Gdańsk University of Technology - Ethernet Lab (Concise)
# Detailed analysis comes from agents when user uploads a proposal PDF
# =============================================================================
EXAMPLE_GRANT = {
    "title": "Advanced Ethernet Laboratory for Next-Generation Industrial Networks",
    "institution": "Gdansk University of Technology (Politechnika Gdanska)",
    "department": "Faculty of Electronics, Telecommunications and Informatics (ETI)",
    "pi_name": "Dr. hab. inz. Adam Kowalski, prof. PG",
    "budget": "2,450,000 PLN (~€550,000)",
    "duration": "36 months (2026-2029)",
    "topic": "Time-Sensitive Networking (TSN) & Industrial Ethernet Research",
    "summary": "Establish a state-of-the-art Ethernet Laboratory focusing on TSN protocols, "
               "Industry 4.0 deterministic communication, and industrial network security. "
               "Partnerships with Intel, Siemens, and regional industry.",
    "goals": [
        "Premier TSN research facility in Central Europe",
        "Train 200+ students annually in industrial networking",
        "15+ peer-reviewed publications",
        "3-5 patent applications"
    ]
}


# =============================================================================
# Page config
# =============================================================================
# Page config
st.set_page_config(
    page_title="Grant Proposal Creator",
    page_icon="📝",
    layout="wide",
    initial_sidebar_state="expanded"  # Show sidebar - has PDF upload & example
)

# Custom CSS for pro workflow appearance
st.markdown("""
<style>
    /* Remove padding for full-width feel */
    .block-container {
        padding-top: 1rem;
        padding-bottom: 0rem;
    }
    
    /* Style the headers */
    .main h1 {
        font-size: 1.8rem;
        margin-bottom: 0.5rem;
    }
    
    /* Chat message styling */
    .stChatMessage {
        background-color: rgba(255,255,255,0.05);
        border-radius: 8px;
    }
    
    /* Agent badge styling */
    .agent-badge {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 4px;
        font-size: 0.75rem;
        font-weight: bold;
        margin-right: 8px;
    }
    
    .agent-analyst { background: #3b82f6; color: white; }
    .agent-scout { background: #10b981; color: white; }
    .agent-writer { background: #8b5cf6; color: white; }
    .agent-critic { background: #f59e0b; color: white; }
    .agent-publisher { background: #ec4899; color: white; }
    .agent-question { background: #ef4444; color: white; }
    .agent-publisher { background: #ec4899; color: white; }
    .agent-question { background: #ef4444; color: white; }
    
    /* Enlarge Avatars */
    [data-testid="stChatMessageAvatar"] {
        width: 3.5rem !important;
        height: 3.5rem !important;
        border-radius: 50%;
        background-color: #222;
        display: flex;
        align-items: center;
        justify-content: center;
    }
    
    /* Ensure message content aligns with big avatar */
    [data-testid="stChatMessageContent"] {
        padding-top: 1rem;
    }
</style>
""", unsafe_allow_html=True)


def initialize_session_state():
    """Initialize all session state variables."""
    defaults = {
        "messages": [],
        "graph": None,
        "graph_state": None,
        "generation_started": False,
        "generation_complete": False,
        "awaiting_input": False,
        "pending_question": None,
        "full_markdown_draft": "",
        "final_pdf_path": None,
        "current_agent": None,
        "active_agent": None, # Track currently working agent key
        # PDF upload state - must persist across reruns
        "architecture_pdf_text": None,
        "uploaded_pdf_name": None
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def render_agent_status(placeholder):
    """Render the top status bar showing agent progress."""
    active = st.session_state.get("active_agent")
    
    # Define workflow steps
    steps = [
        {"id": "requirements_analyst", "label": "📋 Analyst", "desc": "Planning"},
        {"id": "knowledge_scout", "label": "🔍 Scout", "desc": "Researching"},
        {"id": "writer", "label": "✍️ Writer", "desc": "Drafting"},
        {"id": "critic", "label": "⚖️ Critic", "desc": "Reviewing"}
    ]
    
    # Render interactive progress bar
    with placeholder.container():
        cols = st.columns(len(steps))
        for i, step in enumerate(steps):
            is_active = (active == step["id"])
            with cols[i]:
                if is_active:
                    st.markdown(f"**{step['label']}**")
                    st.progress(100, text=step['desc'])
                else:
                    st.markdown(f"<span style='opacity:0.5'>{step['label']}</span>", unsafe_allow_html=True)
                    st.progress(0, text="")
        st.divider()


def add_message(role: str, content: str, agent: Optional[str] = None, evidence: Optional[list] = None, details: Optional[dict] = None):
    """
    Add a message to the chat history.
    
    Args:
        role: Message role (user/assistant)
        content: Main message content
        agent: Agent name (optional)
        evidence: List of retrieved documents (optional, deprecated in favor of details)
        details: Dict with 'label' and 'content' for expandable section (optional)
    """
    msg = {
        "role": role,
        "content": content,
        "agent": agent,
        "evidence": evidence,
        "details": details,  # New generic expandable content
        "timestamp": time.time()
    }
    st.session_state.messages.append(msg)
    return msg


def get_agent_avatar(agent: Optional[str]) -> str:
    """Get avatar emoji for agent type."""
    avatars = {
        "template_architect": "🏗️",
        "requirements_analyst": "📋",
        "human_interaction": "❓",
        "knowledge_scout": "🔍",
        "writer": "✍️",
        "critic": "⚖️",
        "publisher": "📤",
        "system": "🤖",
        "user": "👤"
    }
    return avatars.get(agent, "🤖")


def render_message(msg: dict):
    """Render a single chat message."""
    role = msg.get("role", "assistant")
    content = msg.get("content", "")
    agent = msg.get("agent")
    evidence = msg.get("evidence")
    details = msg.get("details")
    
    avatar = get_agent_avatar(agent if agent else ("user" if role == "user" else "system"))
    
    with st.chat_message(role, avatar=avatar):
        if agent and role == "assistant":
            agent_name = agent.replace("_", " ").title()
            st.caption(f"**{agent_name}**")
        
        st.markdown(content)
        
        # Render evidence expander if present
        if evidence:
            with st.expander(f"📚 View {len(evidence)} Retrieved Contexts", expanded=False):
                for i, doc in enumerate(evidence):
                    source = doc.get("source", "Unknown Source")
                    field = doc.get("for_field", "General")
                    text = doc.get("text", "")
                    score = doc.get("score", 0.0)
                    
                    st.markdown(f"**{i+1}. [{field}]** (Score: {score:.2f})")
                    st.caption(f"Source: {source}")
                    st.text(text[:500] + "..." if len(text) > 500 else text)
                    st.divider()

        # Render generic expandable details if present
        if details:
            label = details.get("label", "View Details")
            detail_content = details.get("content", "")
            if detail_content:
                with st.expander(label, expanded=False):
                    st.markdown(detail_content)


def render_chat_history(container):
    """Render all messages in the chat history."""
    with container:
        for msg in st.session_state.messages:
            render_message(msg)

def update_draft_preview(draft_content: dict, project_title: str = "Grant Proposal"):
    """Update the markdown draft from current draft content."""
    if not draft_content:
        return ""
    
    markdown = f"# {project_title}\n\n"
    for section, content in draft_content.items():
        markdown += f"## {section}\n\n{content}\n\n---\n\n"
    
    return markdown


def render_preview(placeholder, markdown_content):
    """Render the document preview (PDF Preferred)."""
    if not markdown_content:
        return
        
    try:
        pdf_bytes = convert_markdown_to_pdf_bytes(markdown_content)
        if pdf_bytes:
            b64 = base64.b64encode(pdf_bytes).decode('utf-8')
            # Fixed height 600px per user request
            pdf_display = f'<iframe src="data:application/pdf;base64,{b64}" width="100%" height="600" style="height: 600px; width: 100%; border: none;" type="application/pdf"></iframe>'
            placeholder.markdown(pdf_display, unsafe_allow_html=True)
            return
    except Exception as e:
        print(f"Preview PDF Gen Error: {e}")
    
    # Fallback
    placeholder.markdown(markdown_content)


def process_graph_execution(chat_container, preview_placeholder=None):
    """
    Process the graph execution with UI updates.
    All updates are added as messages to Command Center.
    """
    graph = st.session_state.graph
    state = st.session_state.graph_state
    
    if not graph or not state:
        return
    
    try:
        # Run graph streaming - each node output becomes a message
        for output in graph.stream(state, stream_mode="updates"):
            for node_name, node_output in output.items():
                st.session_state.current_agent = node_name
                
                # Merge output into state
                for key, value in node_output.items():
                    if isinstance(value, list) and key in state:
                        # Append lists like logs or evidence? 
                        # Be careful accumulating simple lists blindly if they are not Annotated with add
                        # For GrantProposalState, most lists are replaced unless Annotated.
                        pass
                    state[key] = value
                
                # Use detailed logs if available
                logs = node_output.get("activity_log", [])
                log_content = "\n\n".join(logs) if logs else ""
                
                # Determine message content
                new_msg = None
                
                # Add agent updates to Command Center as messages
                if node_name == "template_architect":
                    schema = node_output.get("selected_template_schema", {})
                    sections = ", ".join(schema.keys()) if schema else "default"
                    msg_text = log_content if log_content else f"🏗️ **Template Architect**\n\n✅ Defined structure: {sections}"
                    new_msg = add_message("assistant", f"🏗️ **Template Architect**\n\n{msg_text}", node_name)
                
                elif node_name == "requirements_analyst":
                    if state.get("awaiting_human_input"):
                        question = state.get("pending_question", "Please provide more information.")
                        new_msg = add_message("assistant", f"❓ **I need more information:**\n\n{question}", "human_interaction")
                        st.session_state.awaiting_input = True
                        st.session_state.pending_question = question
                        st.session_state.graph_state = state
                        
                        # Render immediately before returning
                        if chat_container and new_msg:
                            with chat_container:
                                render_message(new_msg)
                        return  # Pause for user input
                    else:
                        collected = state.get("collected_info", {})
                        filled = [k for k, v in collected.items() if v]
                        # Use logs if strictly more detailed than summary?
                        # User wants the "Requirements Analyst: All required..." logs
                        msg_text = f"```\n{log_content}\n```" if log_content else f"✅ Collected: {', '.join(filled)}"
                        new_msg = add_message("assistant", f"📋 **Requirements Analyst**\n\n{msg_text}", node_name)
                
                elif node_name == "human_interaction":
                    new_msg = add_message("assistant", "💬 Processing your response...", node_name)
                
                elif node_name == "knowledge_scout":
                    evidence = node_output.get("retrieved_evidence", [])
                    msg_text = f"```\n{log_content}\n```" if log_content else f"✅ Found {len(evidence)} relevant documents"
                    new_msg = add_message("assistant", f"🔍 **Knowledge Scout**\n\n{msg_text}", node_name, evidence=evidence)
                
                elif node_name == "writer":
                    drafts = node_output.get("draft_content", {})
                    revision = state.get("revision_count", 1)
                    sections = list(drafts.keys())
                    
                    msg_text = f"```\n{log_content}\n```" if log_content else f"✅ Drafted {len(sections)} sections"
                    new_msg = add_message("assistant", f"✍️ **Writer** (Revision #{revision})\n\n{msg_text}", node_name)
                    
                    # Update preview
                    collected = state.get("collected_info", {})
                    title = collected.get("topic", "Grant Proposal")
                    st.session_state.full_markdown_draft = update_draft_preview(drafts, title)
                    
                    # Update preview placeholder immediately
                    if preview_placeholder:
                        render_preview(preview_placeholder, st.session_state.full_markdown_draft)
                
                elif node_name == "critic":
                    score = node_output.get("verification_score", 0)
                    notes = node_output.get("critique_notes", [])
                    
                    if score >= 0.9:
                        new_msg = add_message("assistant", f"⚖️ **Critic**\n\n✅ **APPROVED!** Score: {score:.2f}/1.0", node_name)
                    else:
                        feedback = notes[-1][:150] + "..." if notes else "Needs improvement"
                        new_msg = add_message("assistant", f"⚖️ **Critic**\n\n⚠️ Score: {score:.2f}/1.0 - Requesting revision\n\n_{feedback}_", node_name)
                
                elif node_name == "publisher":
                    pdf_path = node_output.get("final_pdf_path")
                    if pdf_path:
                        new_msg = add_message("assistant", f"📤 **Publisher**\n\n✅ **PDF Generated!** Ready for download.", node_name)
                        st.session_state.final_pdf_path = pdf_path
                        st.session_state.generation_complete = True
                
                st.session_state.graph_state = state
                
                # Render the new message immediately to the UI
                if chat_container and new_msg:
                    with chat_container:
                        render_message(new_msg)
                    # Force a small sleep to ensure UI update propagates
                    time.sleep(0.05)
        
        # Graph completed successfully
        final_msg = add_message("assistant", "🎉 **Generation Complete!**", "system")
        if chat_container:
            with chat_container:
                render_message(final_msg)
        st.session_state.generation_complete = True
        
    except Exception as e:
        err_msg = add_message("assistant", f"❌ **Error:** {str(e)}", "system")
        if chat_container:
            with chat_container:
                render_message(err_msg)
        st.session_state.generation_complete = True


def handle_user_input(user_input: str, chat_container, preview_placeholder=None, status_placeholder=None):
    """Handle user input - either starting generation or answering questions."""
    if not user_input.strip():
        return
    
    # Add user message to chat
    user_msg = add_message("user", user_input, "user")
    if chat_container:
        with chat_container:
            render_message(user_msg)
    
    # Set up real-time progress callback
    def progress_callback(message: str, agent: Optional[str] = None, preview_content: Optional[str] = None, details: Optional[dict] = None):
        """Callback for real-time progress updates from agents."""
        
        # UPDATE AGENT STATUS
        if agent:
            # Map friendly agent names to IDs if needed (or just use IDs)
            # The agents pass: "requirements_analyst", "writer", "critic", "knowledge_scout"
            st.session_state.active_agent = agent
            if status_placeholder:
                render_agent_status(status_placeholder)
        
        # Add message to chat
        msg = add_message("assistant", message, agent, details=details)
        if chat_container:
            with chat_container:
                render_message(msg)
        
        # Update preview if content provided
        if preview_content and preview_placeholder:
            st.session_state.full_markdown_draft = preview_content
            render_preview(preview_placeholder, preview_content)
    
    set_progress_callback(progress_callback)
    
    try:
        if st.session_state.awaiting_input:
            # User is answering a question - resume graph from human_interaction
            st.session_state.awaiting_input = False
            
            # Add user response to dialogue history
            state = st.session_state.graph_state
            if state:
                dialogue = state.get("user_dialogue_history", [])
                dialogue.append(HumanMessage(content=user_input))
                state["user_dialogue_history"] = dialogue
                st.session_state.graph_state = state
            
            # Create a new graph starting from human_interaction node
            # This will process the user's response and loop back to requirements_analyst
            st.session_state.graph = create_grant_graph(entry_point="human_interaction")
            
            # Continue graph execution
            process_graph_execution(chat_container, preview_placeholder)
            
        elif not st.session_state.generation_started:
            # Starting new generation
            st.session_state.generation_started = True
            start_msg = add_message("assistant", "🚀 **Starting grant proposal generation...**", "system")
            if chat_container:
                with chat_container:
                    render_message(start_msg)
            
            # Initialize graph and state (include uploaded PDF if available)
            graph = create_grant_graph()
            custom_pdf = getattr(st.session_state, 'architecture_pdf_text', None)
            state = create_initial_state(user_input=user_input, custom_pdf_text=custom_pdf)
            
            st.session_state.graph = graph
            st.session_state.graph_state = state
            
            # Start execution
            process_graph_execution(chat_container, preview_placeholder)
    finally:
        # Clean up callback
        clear_progress_callback()


def main():
    """Main application entry point."""
    initialize_session_state()
    
    # =========================================================================
    # SIDEBAR: PDF Upload & Example Grant
    # =========================================================================
    with st.sidebar:
        st.header("📁 Project Resources")
        
        # Example Grant Section
        st.subheader("📋 Example Grant")
        st.caption("Load a sample grant proposal to see the format and get inspired.")
        
        with st.expander("📖 Example: Gdańsk University Ethernet Lab", expanded=False):
            st.markdown(f"""
**{EXAMPLE_GRANT['title']}**

**Institution:** {EXAMPLE_GRANT['institution']}  
**PI:** {EXAMPLE_GRANT['pi_name']}  
**Budget:** {EXAMPLE_GRANT['budget']}  
**Duration:** {EXAMPLE_GRANT['duration']}

{EXAMPLE_GRANT['summary']}
""")
            st.markdown("**Goals:** " + ", ".join(EXAMPLE_GRANT['goals']))
            
            # Copyable example prompt
            st.divider()
            st.caption("📋 **Copy this to chat:**")
            goals_text = ", ".join(EXAMPLE_GRANT['goals'])
            example_text = f"""Create a grant proposal for {EXAMPLE_GRANT['title']} at {EXAMPLE_GRANT['institution']}. PI: {EXAMPLE_GRANT['pi_name']}, Budget: {EXAMPLE_GRANT['budget']}, Duration: {EXAMPLE_GRANT['duration']}. Topic: {EXAMPLE_GRANT['topic']}. Goals: {goals_text}"""
            st.code(example_text, language=None)
        
        st.divider()
        
        # PDF Upload Section - for example proposals or architecture docs
        st.subheader("📎 Upload Reference PDF")
        st.caption("Upload an example proposal or architecture diagram. Agents will analyze it to extract details.")
        
        uploaded_pdf = st.file_uploader(
            "Upload PDF",
            type=["pdf"],
            key="pdf_uploader",  # Unique key to persist across reruns
            help="Maximum 10 pages will be processed. The content will be included in your grant proposal context.",
            label_visibility="collapsed"
        )
        
        # Process uploaded PDF
        if uploaded_pdf is not None:
            # Only process if it's a new file
            if st.session_state.uploaded_pdf_name != uploaded_pdf.name:
                with st.spinner("📄 Processing PDF..."):
                    pdf_text = extract_pdf_text(uploaded_pdf)
                    if pdf_text:
                        st.session_state.architecture_pdf_text = pdf_text
                        st.session_state.uploaded_pdf_name = uploaded_pdf.name
                        st.success(f"✅ Loaded: {uploaded_pdf.name}")
                    else:
                        st.error("❌ Could not extract text from PDF")
            else:
                st.info(f"📄 Loaded: {st.session_state.uploaded_pdf_name}")
        elif st.session_state.uploaded_pdf_name:
            # PDF was previously uploaded but uploader is now empty - show status
            st.info(f"📄 Using: {st.session_state.uploaded_pdf_name}")
        
        # Show uploaded PDF preview
        if st.session_state.architecture_pdf_text:
            with st.expander("👁️ Preview Uploaded PDF Content", expanded=False):
                # Show first 1000 chars
                preview = st.session_state.architecture_pdf_text[:1000]
                if len(st.session_state.architecture_pdf_text) > 1000:
                    preview += "\n\n... [truncated for preview]"
                st.text_area("PDF Content", preview, height=200, disabled=True)
            
            if st.button("🗑️ Remove Uploaded PDF", use_container_width=True):
                st.session_state.architecture_pdf_text = None
                st.session_state.uploaded_pdf_name = None
                st.rerun()
        
        st.divider()
        
        # Reset button
        st.subheader("🔄 Reset")
        if st.button("🔄 Start New Proposal", use_container_width=True):
            # Clear all session state
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()
    
    # =========================================================================
    # MAIN CONTENT
    # =========================================================================
    
    # Header
    st.title("📝 Grant Proposal Creator")
    st.caption("Multi-Agent System with Human-in-the-Loop")
    
    # Agent Status Bar - VISUALIZATION OF ACTIVE AGENT (Full Width)
    status_placeholder = st.empty()
    render_agent_status(status_placeholder)
    
    # Main layout: Split screen
    chat_col, preview_col = st.columns([1, 1], gap="medium")
    
    # LEFT COLUMN: Command Center (Chat Feed)
    with chat_col:
        st.subheader("💬 Command Center")
        
        # Chat container - full height
        chat_container = st.container(height=600)
        
        # Render existing messages
        render_chat_history(chat_container)
        
        # Show pending question highlight
        if st.session_state.awaiting_input and st.session_state.pending_question:
            with chat_container:
                st.info(f"⏳ **Waiting for your response above...**")
        
        # Download buttons removed per request (PDF via iframe)
    
    # RIGHT COLUMN: Live Document Preview
    with preview_col:
        st.subheader("📄 Live Preview")
        
        preview_container = st.container()
        
        with preview_container:
            # Create a placeholder that can be updated dynamically
            preview_placeholder = st.empty()
            
            if st.session_state.full_markdown_draft:
                render_preview(preview_placeholder, st.session_state.full_markdown_draft)
            else:
                with preview_placeholder.container():
                    st.caption("_Document preview will appear here as sections are drafted..._")
                    
                    # Show what info has been collected
                    if st.session_state.graph_state:
                        collected = st.session_state.graph_state.get("collected_info", {})
                        if any(collected.values()):
                            st.markdown("**Collected Information:**")
                            for key, value in collected.items():
                                if value:
                                    label = key.replace("_", " ").title()
                                    st.markdown(f"- **{label}:** {value}")
    
    # Chat input (pinned to bottom)
    st.divider()
    
    if st.session_state.awaiting_input:
        placeholder = "Type your answer..."
    elif st.session_state.generation_complete:
        placeholder = "Type to refine the proposal..."
    elif st.session_state.generation_started:
        placeholder = "Processing..."
    else:
        placeholder = "Describe your grant proposal (e.g., 'Create a grant for AI education at MIT')"
    
    # Standard chat input
    user_input = st.chat_input(placeholder, disabled=st.session_state.generation_started and not st.session_state.awaiting_input and not st.session_state.generation_complete)
    
    if user_input:
        handle_user_input(user_input, chat_container, preview_placeholder, status_placeholder)
        st.rerun()


if __name__ == "__main__":
    main()
