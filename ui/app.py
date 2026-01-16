"""
Streamlit UI for the Notepad Transcript Automation System.
"""
import streamlit as st
import sys
import os
import docx

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.graph import process_transcript
from src.state import TranscriptState

# Page config
st.set_page_config(
    page_title="Meeting Transcript Processor",
    page_icon="📝",
    layout="wide",
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 1rem;
    }
    .section-header {
        font-size: 1.3rem;
        font-weight: 600;
        color: #1f2937;
        margin: 1rem 0 0.5rem 0;
    }
    .success-box {
        padding: 1rem;
        background: linear-gradient(135deg, #d1fae5 0%, #a7f3d0 100%);
        border-radius: 0.5rem;
        border-left: 4px solid #10b981;
    }
    .warning-box {
        padding: 1rem;
        background: linear-gradient(135deg, #fef3c7 0%, #fde68a 100%);
        border-radius: 0.5rem;
        border-left: 4px solid #f59e0b;
    }
    .email-card {
        padding: 1rem;
        background: #f8fafc;
        border-radius: 0.5rem;
        border: 1px solid #e2e8f0;
        margin-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)

# Helper to read file
def read_uploaded_file(uploaded_file):
    try:
        if uploaded_file.name.endswith('.txt'):
            return uploaded_file.getvalue().decode("utf-8")
        elif uploaded_file.name.endswith('.docx'):
            doc = docx.Document(uploaded_file)
            return "\n".join([para.text for para in doc.paragraphs])
        else:
            return None
    except Exception as e:
        st.error(f"Error reading file: {e}")
        return None

# Header
st.markdown('<p class="main-header">📝 Meeting Transcript Processor</p>', unsafe_allow_html=True)
st.markdown("Transform your meeting transcripts into actionable summaries, decisions, and follow-up emails.")

# Sidebar
with st.sidebar:
    st.header("ℹ️ About")
    st.markdown("""
    This tool uses a multi-agent AI system to process meeting transcripts and extract:
    
    - 📋 **Executive Summary** - High-level overview
    - ✅ **Decisions** - Finalized agreements
    - 📌 **Action Items** - Tasks with owners
    - ✉️ **Follow-up Emails** - Personalized drafts
    
    ---
    
    **How to use:**
    1. Upload a transcript file (.txt, .docx) OR paste text directly.
    2. Click "Process Transcript"
    3. Review the outputs in each tab
    """)
    
    st.header("⚙️ Settings")
    show_logs = st.checkbox("Show execution logs", value=False)

# Main content
col1, col2 = st.columns([1, 1])

# Input state initialization
if 'input_text' not in st.session_state:
    st.session_state.input_text = ""

with col1:
    st.markdown("### 📄 Input Transcript")
    
    # File Uploader
    uploaded_file = st.file_uploader("Upload a transcript file", type=["txt", "docx"])
    
    if uploaded_file is not None:
        file_content = read_uploaded_file(uploaded_file)
        if file_content:
            st.session_state.input_text = file_content
            st.success(f"Loaded {len(file_content)} characters from {uploaded_file.name}")

    # Text Area (Sample or Manual Input)
    sample_transcript = """[Team Meeting - 2024-01-15]

Alice: Good morning everyone. Let's discuss the Q1 roadmap.

Bob: I've reviewed the proposals. I think Option A is the best path forward.

Alice: I agree. Let's go with Option A for the Q1 roadmap. That's our decision.

Charlie: Great. I'll prepare the implementation timeline by Friday.

Bob: I'll handle the budget proposal. Should have it ready by next Wednesday.

Alice: Perfect. Charlie, can you also set up the kick-off meeting for Monday?

Charlie: Sure, I'll send the invite today.

Alice: One more thing - we decided to use the new project management tool starting next month.

Bob: I'll coordinate with IT to get everyone set up.

Alice: Thanks everyone. Let's reconvene next week with updates."""
    
    if st.button("📋 Load Sample Transcript"):
        st.session_state.input_text = sample_transcript
    
    transcript_input = st.text_area(
        "Paste or edit transcript here:",
        height=400,
        placeholder="Enter your meeting transcript...",
        value=st.session_state.input_text
    )
    
    # Update state if manually edited
    if transcript_input != st.session_state.input_text:
        st.session_state.input_text = transcript_input
    
    process_btn = st.button("🚀 Process Transcript", type="primary", use_container_width=True)

# Process and display results
if process_btn and transcript_input:
    with col2:
        with st.spinner("🔄 Processing transcript..."):
            try:
                result = process_transcript(transcript_input)
                
                # Store result in session state
                st.session_state['result'] = result
                
            except Exception as e:
                st.error(f"❌ Error processing transcript: {str(e)}")
                st.session_state['result'] = None

# Display results if available
if 'result' in st.session_state and st.session_state['result']:
    result = st.session_state['result']
    
    with col2:
        # Status indicator
        if result.status == "completed":
            st.markdown('<div class="success-box">✅ Processing completed successfully!</div>', unsafe_allow_html=True)
        elif result.requires_human_review:
            st.markdown('<div class="warning-box">⚠️ Some items require human review</div>', unsafe_allow_html=True)
        
        # Tabs for different outputs
        tab1, tab2, tab3, tab4 = st.tabs(["📋 Summary", "✅ Decisions", "📌 Actions", "✉️ Emails"])
        
        with tab1:
            if result.summary_output and result.summary_output.summary:
                st.markdown("### Executive Summary")
                st.write(result.summary_output.summary)
                
                if result.summary_output.key_topics:
                    st.markdown("### Key Topics")
                    for topic in result.summary_output.key_topics:
                        st.markdown(f"- {topic}")
                
                st.caption(f"Confidence: {result.summary_output.confidence:.0%}")
            else:
                st.info("No summary generated")
        
        with tab2:
            if result.decisions:
                st.markdown("### Decisions Made")
                for i, decision in enumerate(result.decisions, 1):
                    with st.expander(f"Decision {i}: {decision.decision[:50]}...", expanded=True):
                        st.write(decision.decision)
                        if decision.source_span:
                            st.caption(f"📍 Source: {decision.source_span}")
                        st.caption(f"Confidence: {decision.confidence:.0%}")
            else:
                st.info("No decisions extracted")
        
        with tab3:
            if result.assigned_actions:
                st.markdown("### Action Items")
                for action in result.assigned_actions:
                    with st.container():
                        col_task, col_owner, col_deadline = st.columns([3, 1, 1])
                        with col_task:
                            st.write(f"📌 {action.task}")
                        with col_owner:
                            st.write(f"👤 {action.owner}")
                        with col_deadline:
                            st.write(f"📅 {action.deadline or 'TBD'}")
                        st.divider()
            else:
                st.info("No action items extracted")
        
        with tab4:
            if result.emails:
                st.markdown("### Follow-up Emails")
                for email in result.emails:
                    st.markdown(f'<div class="email-card">', unsafe_allow_html=True)
                    st.markdown(f"**To:** {email.to}")
                    st.markdown(f"**Subject:** {email.subject}")
                    st.text_area(
                        "Email Body",
                        email.body,
                        height=200,
                        key=f"email_{email.to}",
                        label_visibility="collapsed"
                    )
                    st.markdown('</div>', unsafe_allow_html=True)
            else:
                st.info("No emails generated")
        
        # Human review warnings
        if result.requires_human_review and result.human_review_reasons:
            st.warning("### ⚠️ Items Requiring Review")
            for reason in result.human_review_reasons:
                st.write(f"- {reason}")
        
        # Execution logs
        if show_logs and result.execution_log:
            with st.expander("📜 Execution Logs"):
                for log in result.execution_log:
                    st.text(log)

elif process_btn and not transcript_input:
    with col2:
        st.warning("⚠️ Please enter a transcript to process")
