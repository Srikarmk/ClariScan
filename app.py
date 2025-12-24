"""
AI Voice Radiology Report Summarizer - Main Streamlit Application
"""

import streamlit as st
import os
import uuid
import tempfile
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import backend services
import sys
sys.path.append(str(Path(__file__).parent))
from backend.gemini_service import GeminiService, RadiologyReport
from backend.tts_service import TTSService
from backend.datadog_logger import DatadogLogger

# Page configuration
st.set_page_config(
    page_title="AI Voice Radiology Summarizer",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS for better UI
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 1rem;
    }
    .urgency-badge {
        padding: 0.5rem 1rem;
        border-radius: 5px;
        font-weight: bold;
        font-size: 1.2rem;
        text-align: center;
        margin: 1rem 0;
    }
    .urgency-low {
        background-color: #d4edda;
        color: #155724;
    }
    .urgency-moderate {
        background-color: #fff3cd;
        color: #856404;
    }
    .urgency-critical {
        background-color: #f8d7da;
        color: #721c24;
    }
    .disclaimer {
        background-color: #fff3cd;
        padding: 1rem;
        border-radius: 5px;
        border-left: 4px solid #ffc107;
        margin: 1rem 0;
        font-size: 0.9rem;
        color: #856404;
    }
    .disclaimer strong {
        color: #721c24;
    }
    .loading-container {
        display: flex;
        align-items: center;
        justify-content: center;
        padding: 2rem;
    }
    .spinner {
        border: 4px solid #f3f3f3;
        border-top: 4px solid #1f77b4;
        border-radius: 50%;
        width: 40px;
        height: 40px;
        animation: spin 1s linear infinite;
        margin-right: 1rem;
    }
    @keyframes spin {
        0% { transform: rotate(0deg); }
        100% { transform: rotate(360deg); }
    }
    .loading-text {
        font-size: 1.1rem;
        color: #1f77b4;
        font-weight: 500;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'initialized' not in st.session_state:
    st.session_state.initialized = True
    st.session_state.report_result = None
    st.session_state.audio_file_path = None
    st.session_state.processing = False
    
    # Initialize services
    try:
        st.session_state.gemini_service = GeminiService()
        st.session_state.tts_service = TTSService()
        # Initialize Datadog logger with US5 site
        try:
            st.session_state.datadog_logger = DatadogLogger(site="us5.datadoghq.com")
            st.session_state.datadog_enabled = True
        except Exception as datadog_error:
            st.session_state.datadog_logger = None
            st.session_state.datadog_enabled = False
        st.session_state.services_ready = True
    except Exception as e:
        st.session_state.services_ready = False
        st.session_state.error_message = str(e)

# Header
st.markdown('<div class="main-header">🏥 AI Voice Radiology Report Summarizer</div>', unsafe_allow_html=True)

# Check if services are ready
if not st.session_state.services_ready:
    st.error(f"⚠️ Service initialization failed: {st.session_state.error_message}")
    st.info("Please check your API keys in the .env file")
    st.stop()

# Disclaimer
with st.expander("⚠️ Important Medical Disclaimer", expanded=False):
    st.markdown("""
    <div class="disclaimer">
    <strong>PROTOTYPE EDUCATIONAL TOOL</strong><br>
    This application is a prototype developed for educational and hackathon purposes only. 
    It is <strong>NOT a medical device</strong> and should <strong>NOT be used for diagnostic purposes</strong> 
    or clinical decision-making. Always consult with qualified healthcare professionals for medical advice.
    </div>
    """, unsafe_allow_html=True)

# Main content
col1, col2 = st.columns([3, 2])

with col1:
    st.subheader("📄 Input Radiology Report")
    
    # Report input
    report_text = st.text_area(
        "Paste radiology report here:",
        height=300,
        placeholder="Enter radiology report text...\n\nExample:\nEXAMINATION: CT Head without contrast\n\nCLINICAL HISTORY: ...\n\nFINDINGS: ...\n\nIMPRESSION: ..."
    )
    
    # Sample reports dropdown
    st.markdown("**Or select a sample report:**")
    sample_choice = st.selectbox(
        "Choose sample:",
        ["", "Critical: Brain Hemorrhage", "Moderate: Possible Pneumonia", "Low: Normal Chest X-ray"],
        label_visibility="collapsed"
    )
    
    if sample_choice:
        samples = {
            "Critical: Brain Hemorrhage": """EXAMINATION: CT Head without contrast

CLINICAL HISTORY: 65-year-old male with sudden severe headache and altered mental status

FINDINGS:
There is a large acute intraparenchymal hemorrhage in the right basal ganglia measuring approximately 4.5 x 3.2 cm. Associated mass effect with 8mm leftward midline shift. The ventricular system is compressed. No evidence of acute herniation at this time. No additional intracranial hemorrhage identified.

IMPRESSION:
Large acute right basal ganglia hemorrhage with significant mass effect and midline shift. Neurosurgical consultation recommended urgently.""",
            
            "Moderate: Possible Pneumonia": """EXAMINATION: Chest X-ray, PA and lateral

CLINICAL HISTORY: 45-year-old female with cough, fever, and shortness of breath

FINDINGS:
There is a patchy opacity in the right lower lobe consistent with airspace disease. No pleural effusion. Heart size is normal. No pneumothorax.

IMPRESSION:
Right lower lobe airspace opacity, likely representing pneumonia. Clinical correlation and follow-up recommended. Consider antibiotic therapy if clinically indicated.""",
            
            "Low: Normal Chest X-ray": """EXAMINATION: Chest X-ray, PA and lateral

CLINICAL HISTORY: Routine pre-operative evaluation

FINDINGS:
The heart size is normal. The lungs are clear without focal consolidation, pleural effusion, or pneumothorax. The mediastinal contours are unremarkable. Bony structures are intact.

IMPRESSION:
Normal chest radiograph. No acute cardiopulmonary abnormality."""
        }
        report_text = samples.get(sample_choice, "")
        st.rerun()
    
    # Process button
    process_button = st.button("🔄 Summarize & Generate Audio", type="primary", use_container_width=True, disabled=st.session_state.processing)
    
    if process_button and report_text:
        st.session_state.processing = True
        
        # Generate unique report ID
        report_id = str(uuid.uuid4())[:8]
        
        # Create progress container
        progress_container = st.container()
        
        with progress_container:
            # Step 1: Gemini
            with st.spinner("🤖 Analyzing report with Gemini AI..."):
                report, gemini_latency, gemini_success = st.session_state.gemini_service.summarize_report(report_text)
                
                # Log to Datadog
                if st.session_state.datadog_enabled and st.session_state.datadog_logger:
                    try:
                        st.session_state.datadog_logger.log_gemini_call(
                            latency_ms=gemini_latency,
                            success=gemini_success,
                            urgency_level=report.urgency_level,
                            report_id=report_id
                        )
                    except:
                        pass
            
            if gemini_success:
                st.success(f"✅ Analysis complete! ({gemini_latency:.0f}ms)")
                
                # Step 2: TTS
                with st.spinner("🔊 Generating audio with ElevenLabs..."):
                    audio_bytes, tts_latency, tts_success = st.session_state.tts_service.generate_summary_audio(
                        summary=report.plain_language_summary,
                        urgency_level=report.urgency_level
                    )
                    
                    # Save audio to temporary file
                    audio_path = None
                    if tts_success and audio_bytes:
                        try:
                            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.mp3')
                            temp_file.write(audio_bytes)
                            temp_file.close()
                            audio_path = temp_file.name
                        except Exception as e:
                            st.warning(f"Could not save audio: {e}")
                    
                    # Log to Datadog
                    if st.session_state.datadog_enabled and st.session_state.datadog_logger:
                        try:
                            st.session_state.datadog_logger.log_tts_call(
                                latency_ms=tts_latency,
                                success=tts_success,
                                audio_size_bytes=len(audio_bytes) if audio_bytes else 0,
                                report_id=report_id
                            )
                        except:
                            pass
                
                if tts_success:
                    st.success(f"✅ Audio generated! ({tts_latency:.0f}ms)")
                else:
                    st.warning("⚠️ Audio generation failed")
                
                # Store results
                st.session_state.report_result = report
                st.session_state.audio_file_path = audio_path
                st.session_state.report_id = report_id
                st.session_state.processing = False
                
                st.balloons()
                st.rerun()
            else:
                st.error("❌ Failed to analyze report")
                st.session_state.processing = False

with col2:
    st.subheader("📊 Summary Results")
    
    if st.session_state.report_result:
        report = st.session_state.report_result
        
        # Urgency badge
        urgency_class = f"urgency-{report.urgency_level.lower()}"
        st.markdown(
            f'<div class="urgency-badge {urgency_class}">Urgency: {report.urgency_level.upper()}</div>',
            unsafe_allow_html=True
        )
        
        # Key findings
        st.markdown("**🔍 Key Findings:**")
        for finding in report.key_findings:
            st.markdown(f"• {finding}")
        
        st.markdown("---")
        
        # Impression
        st.markdown("**📋 Clinical Impression:**")
        st.info(report.impression)
        
        st.markdown("---")
        
        # Plain language summary
        st.markdown("**💬 Plain Language Summary:**")
        st.write(report.plain_language_summary)
        
        st.markdown("---")
        
        # Audio player
        st.markdown("**🔊 Audio Summary:**")
        if st.session_state.audio_file_path and os.path.exists(st.session_state.audio_file_path):
            try:
                with open(st.session_state.audio_file_path, 'rb') as audio_file:
                    audio_bytes = audio_file.read()
                st.audio(audio_bytes, format="audio/mp3")
            except Exception as e:
                st.error(f"Error loading audio: {e}")
        else:
            st.warning("Audio not available")
        
        # Report ID
        if hasattr(st.session_state, 'report_id'):
            st.caption(f"Report ID: {st.session_state.report_id}")
    else:
        st.info("👈 Enter a radiology report and click 'Summarize' to see results")

# Sidebar with info
with st.sidebar:
    st.header("ℹ️ About")
    st.markdown("""
    This AI-powered tool:
    
    1. **Analyzes** radiology reports using Google Gemini
    2. **Extracts** key findings and urgency level
    3. **Generates** voice summaries with ElevenLabs
    4. **Monitors** performance with Datadog
    
    Built for healthcare professionals to quickly understand radiology findings.
    """)
    
    st.markdown("---")
    st.markdown("**🏥 Powered by:**")
    st.markdown("• Google Gemini AI")
    st.markdown("• ElevenLabs TTS")
    st.markdown("• Datadog Observability")