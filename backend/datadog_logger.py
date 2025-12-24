"""
Datadog observability integration for tracking metrics, logs, and alerts.
"""

import os
import time
from typing import Optional, Dict, Any
from datadog_api_client import ApiClient, Configuration
from datadog_api_client.v1.api.metrics_api import MetricsApi
from datadog_api_client.v1.model.metrics_payload import MetricsPayload
from datadog_api_client.v1.model.series import Series
from datadog_api_client.v1.model.point import Point
from datadog_api_client.v2.api.logs_api import LogsApi
from datadog_api_client.v2.model.http_log import HTTPLog
from datadog_api_client.v2.model.http_log_item import HTTPLogItem
import logging


class DatadogLogger:
    def __init__(
        self,
        api_key: Optional[str] = None,
        app_key: Optional[str] = None,
        site: str = "us5.datadoghq.com"
    ):
        """
        Initialize Datadog logger.
        
        Args:
            api_key: Datadog API key
            app_key: Datadog Application key
            site: Datadog site (default: datadoghq.com)
        """
        self.api_key = api_key or os.getenv("DATADOG_API_KEY")
        self.app_key = app_key or os.getenv("DATADOG_APP_KEY")
        self.site = site or os.getenv("DATADOG_SITE", "datadoghq.com")
        
        if not self.api_key:
            print("WARNING: DATADOG_API_KEY not found - Datadog metrics will not be sent")
            self.enabled = False
            return
        
        print(f"DEBUG: API Key (first 8): {self.api_key[:8] if self.api_key else 'MISSING'}")
        print(f"DEBUG: App Key (first 8): {self.app_key[:8] if self.app_key else 'MISSING'}")
        print(f"DEBUG: Site: {self.site}")
        print(f"DEBUG: Full API URL will be: https://api.{self.site}/api/v1/series")
        
        # Configure Datadog client
        self.configuration = Configuration()
        self.configuration.api_key["apiKeyAuth"] = self.api_key
        if self.app_key:
            self.configuration.api_key["appKeyAuth"] = self.app_key
        self.configuration.server_variables["site"] = self.site
        
        # Setup logging
        self.logger = logging.getLogger("radiology_summarizer")
        self.logger.setLevel(logging.INFO)
        
        # Test connection and validation (non-blocking)
        self.enabled = True
        try:
            self._validate_connection()
        except Exception as e:
            # Don't fail initialization if validation fails
            self.logger.warning(f"Datadog validation failed but continuing: {e}")
    
    def _validate_connection(self):
        """Validate Datadog API and App keys using the validation endpoint"""
        try:
            from datadog_api_client.v1.api.authentication_api import AuthenticationApi
            print("Validating Datadog API keys...")
            
            with ApiClient(self.configuration) as api_client:
                auth_api = AuthenticationApi(api_client)
                result = auth_api.validate()
                
                if result.valid:
                    print("OK: Datadog API keys validated successfully!")
                    return True
                else:
                    print("ERROR: Datadog API key validation failed")
                    return False
                    
        except Exception as e:
            error_msg = str(e)
            
            # Parse the error to give helpful feedback
            if "403" in error_msg or "Forbidden" in error_msg:
                print("=" * 60)
                print("ERROR: Datadog validation failed with 403 Forbidden")
                print("=" * 60)
                print("\nThis means your App Key doesn't have the required permissions.")
                print("\nTo fix this:")
                print("1. Go to: https://app.datadoghq.com/organization-settings/api-keys")
                print("2. Click 'Application Keys' tab")
                print("3. Find your App Key and click 'Edit'")
                print("4. Enable these permissions:")
                print("   - Authentication (required for validation)")
                print("   - API Access")
                print("   - Metrics Write")
                print("5. Save and wait 30 seconds")
                print("6. Restart your app")
                print("\nNote: Metrics may still work even if validation fails,")
                print("      but fixing this will ensure full functionality.")
                print("=" * 60)
            elif "401" in error_msg or "Unauthorized" in error_msg:
                print("=" * 60)
                print("ERROR: Datadog validation failed with 401 Unauthorized")
                print("=" * 60)
                print("\nThis means your API Key or App Key is invalid.")
                print("\nTo fix this:")
                print("1. Verify DATADOG_API_KEY in your .env file")
                print("2. Verify DATADOG_APP_KEY in your .env file")
                print("3. Generate new keys from Datadog dashboard if needed")
                print("=" * 60)
            else:
                print(f"ERROR: Datadog validation failed: {error_msg}")
                print("\nCheck your API keys and permissions in Datadog dashboard.")
            
            # Don't disable metrics - they might still work
            return False
        
    def send_metric(
        self,
        metric_name: str,
        value: float,
        tags: Optional[list[str]] = None,
        metric_type: str = "gauge"
    ):
        """
        Send a custom metric to Datadog.
        
        Args:
            metric_name: Name of the metric (e.g., 'radiology.gemini.latency')
            value: Metric value
            tags: Optional list of tags
            metric_type: Type of metric (gauge, count, rate)
        """
        if not hasattr(self, 'enabled') or not self.enabled:
            return
        
        try:
            with ApiClient(self.configuration) as api_client:
                api_instance = MetricsApi(api_client)
                
                current_time = int(time.time())
                series = Series(
                    metric=metric_name,
                    type=metric_type,
                    points=[Point([current_time, value])],
                    tags=tags or []
                )
                
                body = MetricsPayload(series=[series])
                api_instance.submit_metrics(body=body)
                # Success - metric sent (silent in production, uncomment for debugging)
                # print(f"✓ Sent metric: {metric_name}={value}")
                
        except Exception as e:
            error_msg = str(e)
            # Log all errors
            self.logger.error(f"Failed to send metric {metric_name}: {error_msg}")
            
            # Only print authentication errors to console (they're important)
            if "403" in error_msg or "Forbidden" in error_msg:
                print(f"WARNING: Datadog 403 Forbidden for {metric_name}")
                print("   Your API key may not have 'Metrics Write' permission")
                print("   Check: Organization Settings → API Keys → Edit your key")
            elif "401" in error_msg or "Unauthorized" in error_msg:
                print(f"WARNING: Datadog 401 Unauthorized for {metric_name}")
                print("   Your API key may be invalid or expired")
                print("   Generate a new key from Datadog dashboard")
    
    def log_gemini_call(
        self,
        latency_ms: float,
        success: bool,
        urgency_level: str,
        report_id: Optional[str] = None
    ):
        """
        Log a Gemini API call with metrics.
        
        Args:
            latency_ms: API call latency in milliseconds
            success: Whether the call succeeded
            urgency_level: Extracted urgency level
            report_id: Optional report identifier
        """
        tags = [
            f"service:gemini",
            f"success:{success}",
            f"urgency:{urgency_level.lower()}"
        ]
        
        if report_id:
            tags.append(f"report_id:{report_id}")
        
        # Send latency metric
        self.send_metric(
            "radiology_summarizer.gemini.latency_ms",
            latency_ms,
            tags=tags
        )
        
        # Send success/failure count
        self.send_metric(
            "radiology_summarizer.gemini.calls",
            1,
            tags=tags,
            metric_type="count"
        )
        
        # Send critical urgency alert
        if urgency_level == "Critical":
            self.send_metric(
                "radiology_summarizer.critical_cases",
                1,
                tags=tags,
                metric_type="count"
            )
            self.logger.warning(
                f"CRITICAL urgency detected - Report ID: {report_id}"
            )
        
        # Log the event
        log_msg = (
            f"Gemini API call - "
            f"Latency: {latency_ms:.2f}ms, "
            f"Success: {success}, "
            f"Urgency: {urgency_level}"
        )
        
        if success:
            self.logger.info(log_msg)
        else:
            self.logger.error(log_msg)
    
    def log_tts_call(
        self,
        latency_ms: float,
        success: bool,
        audio_size_bytes: int = 0,
        report_id: Optional[str] = None
    ):
        """
        Log an ElevenLabs TTS API call.
        
        Args:
            latency_ms: API call latency in milliseconds
            success: Whether the call succeeded
            audio_size_bytes: Size of generated audio
            report_id: Optional report identifier
        """
        tags = [
            f"service:elevenlabs",
            f"success:{success}"
        ]
        
        if report_id:
            tags.append(f"report_id:{report_id}")
        
        # Send latency metric
        self.send_metric(
            "radiology_summarizer.tts.latency_ms",
            latency_ms,
            tags=tags
        )
        
        # Send call count
        self.send_metric(
            "radiology_summarizer.tts.calls",
            1,
            tags=tags,
            metric_type="count"
        )
        
        # Send audio size if available
        if audio_size_bytes > 0:
            self.send_metric(
                "radiology_summarizer.tts.audio_size_bytes",
                audio_size_bytes,
                tags=tags
            )
        
        log_msg = (
            f"TTS API call - "
            f"Latency: {latency_ms:.2f}ms, "
            f"Success: {success}, "
            f"Audio size: {audio_size_bytes} bytes"
        )
        
        if success:
            self.logger.info(log_msg)
        else:
            self.logger.error(log_msg)
    
    def log_error(self, error_type: str, error_message: str, tags: Optional[list[str]] = None):
        """
        Log an error event.
        
        Args:
            error_type: Type of error (e.g., 'api_failure', 'validation_error')
            error_message: Error description
            tags: Optional tags
        """
        all_tags = tags or []
        all_tags.append(f"error_type:{error_type}")
        
        self.send_metric(
            "radiology_summarizer.errors",
            1,
            tags=all_tags,
            metric_type="count"
        )
        
        self.logger.error(f"{error_type}: {error_message}")
    
    def test_connection(self) -> bool:
        """
        Test if Datadog connection is working by sending a test metric.
        
        Returns:
            True if test metric was sent successfully, False otherwise
        """
        if not hasattr(self, 'enabled') or not self.enabled:
            print("❌ Datadog is not enabled (missing API key)")
            return False
        
        try:
            print("Testing Datadog connection by sending a test metric...")
            # Send metric directly to test
            with ApiClient(self.configuration) as api_client:
                api_instance = MetricsApi(api_client)
                
                current_time = int(time.time())
                series = Series(
                    metric="radiology_summarizer.test.connection",
                    type="gauge",
                    points=[Point([current_time, 1.0])],
                    tags=["test:true"]
                )
                
                body = MetricsPayload(series=[series])
                api_instance.submit_metrics(body=body)
                print("OK: Test metric sent successfully!")
                print("   Check your Datadog dashboard in 1-2 minutes to verify")
                print("   Search for: radiology_summarizer.test.connection")
                return True
        except Exception as e:
            error_msg = str(e)
            if "403" in error_msg or "Forbidden" in error_msg:
                print(f"❌ Datadog test failed with 403 Forbidden")
                print("   This usually means:")
                print("   1. Your API key doesn't have 'Metrics Write' permission")
                print("   2. Your API key is invalid or expired")
                print("   3. Check Organization Settings → API Keys in Datadog")
            else:
                print(f"❌ Datadog test failed: {error_msg}")
            return False


# Example usage
if __name__ == "__main__":
    logger = DatadogLogger()
    
    # Simulate logging a successful Gemini call with critical urgency
    print("Logging critical case...")
    logger.log_gemini_call(
        latency_ms=1250.5,
        success=True,
        urgency_level="Critical",
        report_id="test_001"
    )
    
    # Simulate logging a TTS call
    print("Logging TTS call...")
    logger.log_tts_call(
        latency_ms=890.3,
        success=True,
        audio_size_bytes=524288,
        report_id="test_001"
    )
    
    print("Metrics sent to Datadog!")
