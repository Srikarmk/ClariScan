"""
Gemini API service for radiology report summarization.
Extracts key findings, impression, and urgency level from radiology reports.
"""

import os
import json
import time
import warnings
from typing import Dict, Optional
from pydantic import BaseModel, Field

# Try to import both APIs and determine which to use
USE_NEW_API = False
genai_new = None
genai_old = None

try:
    import google.genai as genai_new
    # Check if it has the Client class (new API)
    if hasattr(genai_new, 'Client'):
        USE_NEW_API = True
except ImportError:
    pass

# Always import the old API as fallback (suppress deprecation warning if new API is available)
if USE_NEW_API:
    # Suppress deprecation warning since we're using the new API
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", FutureWarning)
        try:
            import google.generativeai as genai_old
        except ImportError:
            genai_old = None
else:
    try:
        import google.generativeai as genai_old
    except ImportError:
        raise ImportError("Neither google.genai nor google.generativeai is available")


class RadiologyReport(BaseModel):
    """Structured output from Gemini"""
    key_findings: list[str] = Field(description="3-5 bullet points of key findings")
    impression: str = Field(description="Brief clinical impression")
    urgency_level: str = Field(description="One of: Low, Moderate, Critical")
    plain_language_summary: str = Field(description="Layperson explanation")


class GeminiService:
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Gemini service.
        
        Args:
            api_key: Google Gemini API key (or set GEMINI_API_KEY env var)
        """
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY not found")
        
        # Initialize based on available API
        if USE_NEW_API:
            # New google.genai API - uses Client
            self.client = genai_new.Client(api_key=self.api_key)
            self.model_name = 'gemini-2.5-flash'
            self.use_new_api = True
        else:
            # Old google.generativeai API
            genai_old.configure(api_key=self.api_key)
            self.model = genai_old.GenerativeModel('gemini-2.0-flash')
            self.use_new_api = False
        
    def _build_prompt(self, report_text: str) -> str:
        """Build structured prompt for Gemini"""
        return f"""You are an expert radiology assistant. Analyze the following radiology report and extract structured information.

RADIOLOGY REPORT:
{report_text}

INSTRUCTIONS:
Respond ONLY with valid JSON matching this exact structure (no markdown, no code blocks):
{{
    "key_findings": ["finding 1", "finding 2", "finding 3"],
    "impression": "brief clinical impression in 1-2 sentences",
    "urgency_level": "Low|Moderate|Critical",
    "plain_language_summary": "explanation suitable for a patient or non-clinician"
}}

URGENCY CRITERIA:
- Critical: Life-threatening findings (e.g., large hemorrhage, pneumothorax, acute stroke, massive PE)
- Moderate: Significant abnormalities requiring prompt follow-up (e.g., possible malignancy, infection)
- Low: Minor findings, normal variants, or stable chronic changes

Respond with JSON only:"""
    
    def summarize_report(self, report_text: str) -> tuple[RadiologyReport, float, bool]:
        """
        Summarize a radiology report using Gemini.
        
        Args:
            report_text: Raw radiology report text
            
        Returns:
            Tuple of (structured_report, latency_ms, success)
        """
        start_time = time.time()
        
        try:
            prompt = self._build_prompt(report_text)
            
            if self.use_new_api:
                # New google.genai API
                response = self.client.models.generate_content(
                    model=self.model_name,
                    contents=prompt
                )
                # Extract text from new API response structure
                # The response might have a different structure, try common patterns
                if hasattr(response, 'text'):
                    response_text = response.text.strip()
                elif hasattr(response, 'candidates') and len(response.candidates) > 0:
                    # Some API versions return candidates array
                    response_text = response.candidates[0].content.parts[0].text.strip()
                else:
                    # Try to get text from response directly
                    response_text = str(response).strip()
            else:
                # Old google.generativeai API
                response = self.model.generate_content(prompt)
                response_text = response.text.strip()
            
            # Remove markdown code blocks if present
            if response_text.startswith("```"):
                lines = response_text.split("\n")
                response_text = "\n".join(lines[1:-1])
            if response_text.startswith("json"):
                response_text = response_text[4:].strip()
            
            # Parse JSON
            data = json.loads(response_text)
            
            # Validate with Pydantic
            report = RadiologyReport(**data)
            
            latency_ms = (time.time() - start_time) * 1000
            return report, latency_ms, True
            
        except Exception as e:
            latency_ms = (time.time() - start_time) * 1000
            print(f"Gemini API error: {e}")
            
            # Return fallback
            fallback = RadiologyReport(
                key_findings=["Error processing report"],
                impression="Unable to generate summary",
                urgency_level="Low",
                plain_language_summary="The system encountered an error processing this report."
            )
            return fallback, latency_ms, False


# Example usage
if __name__ == "__main__":
    # Sample report for testing
    sample_report = """
    EXAMINATION: CT Head without contrast
    
    CLINICAL HISTORY: 65-year-old male with sudden severe headache
    
    FINDINGS:
    There is a large acute intraparenchymal hemorrhage in the right basal ganglia 
    measuring approximately 4.5 x 3.2 cm. Associated mass effect with 8mm leftward 
    midline shift. Ventricular system is compressed. No evidence of herniation at 
    this time.
    
    IMPRESSION:
    Large acute right basal ganglia hemorrhage with significant mass effect and 
    midline shift. Neurosurgical consultation recommended urgently.
    """
    
    service = GeminiService()
    report, latency, success = service.summarize_report(sample_report)
    
    print(f"Success: {success}")
    print(f"Latency: {latency:.2f}ms")
    print(f"\nKey Findings:")
    for finding in report.key_findings:
        print(f"  • {finding}")
    print(f"\nImpression: {report.impression}")
    print(f"Urgency: {report.urgency_level}")
    print(f"\nPlain Language: {report.plain_language_summary}")
