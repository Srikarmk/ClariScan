"""
Script to automatically create Datadog dashboard and monitors for the radiology summarizer.
Run this after your API keys are set up.
"""

import os
from dotenv import load_dotenv
from datadog_api_client import ApiClient, Configuration
from datadog_api_client.v1.api.dashboards_api import DashboardsApi
from datadog_api_client.v1.api.monitors_api import MonitorsApi
from datadog_api_client.v1.model.dashboard import Dashboard
from datadog_api_client.v1.model.dashboard_layout_type import DashboardLayoutType
from datadog_api_client.v1.model.widget import Widget
from datadog_api_client.v1.model.timeseries_widget_definition import TimeseriesWidgetDefinition
from datadog_api_client.v1.model.timeseries_widget_definition_type import TimeseriesWidgetDefinitionType
from datadog_api_client.v1.model.timeseries_widget_request import TimeseriesWidgetRequest
from datadog_api_client.v1.model.formula_and_function_metric_query_definition import FormulaAndFunctionMetricQueryDefinition
from datadog_api_client.v1.model.formula_and_function_metric_data_source import FormulaAndFunctionMetricDataSource
from datadog_api_client.v1.model.widget_layout import WidgetLayout
from datadog_api_client.v1.model.monitor import Monitor
from datadog_api_client.v1.model.monitor_type import MonitorType

load_dotenv()

def validate_datadog_keys():
    """Validate Datadog API and App keys"""
    api_key = os.getenv("DATADOG_API_KEY")
    app_key = os.getenv("DATADOG_APP_KEY")
    site = os.getenv("DATADOG_SITE", "datadoghq.com")
    
    if not api_key:
        raise ValueError("DATADOG_API_KEY not found in environment variables")
    if not app_key:
        raise ValueError("DATADOG_APP_KEY not found in environment variables")
    
    print(f"✓ API Key found: {api_key[:8]}...")
    print(f"✓ App Key found: {app_key[:8]}...")
    print(f"✓ Datadog site: {site}")
    
    # Try to validate keys
    try:
        from datadog_api_client.v1.api.authentication_api import AuthenticationApi
        configuration = Configuration()
        configuration.api_key["apiKeyAuth"] = api_key
        configuration.api_key["appKeyAuth"] = app_key
        configuration.server_variables["site"] = site
        
        with ApiClient(configuration) as api_client:
            auth_api = AuthenticationApi(api_client)
            auth_api.validate()
            print("✓ API keys validated successfully!")
            return True
    except Exception as e:
        error_msg = str(e)
        if "403" in error_msg or "Forbidden" in error_msg:
            print("⚠ Warning: Keys may not have sufficient permissions")
            print("   The keys are valid but may lack required scopes")
        else:
            print(f"⚠ Validation check failed: {e}")
        return False

def create_dashboard():
    """Create a Datadog dashboard for radiology summarizer metrics"""
    
    api_key = os.getenv("DATADOG_API_KEY")
    app_key = os.getenv("DATADOG_APP_KEY")
    site = os.getenv("DATADOG_SITE", "datadoghq.com")
    
    if not api_key:
        raise ValueError("DATADOG_API_KEY not found in environment variables")
    if not app_key:
        raise ValueError("DATADOG_APP_KEY not found in environment variables")
    
    configuration = Configuration()
    configuration.api_key["apiKeyAuth"] = api_key
    configuration.api_key["appKeyAuth"] = app_key
    configuration.server_variables["site"] = site
    
    with ApiClient(configuration) as api_client:
        api_instance = DashboardsApi(api_client)
        
        # Define dashboard
        dashboard = Dashboard(
            title="Radiology Summarizer - Observability",
            description="Real-time monitoring of AI-powered radiology report summarization",
            layout_type=DashboardLayoutType.ORDERED,
            widgets=[
                # Gemini API Latency
                Widget(
                    definition=TimeseriesWidgetDefinition(
                        type=TimeseriesWidgetDefinitionType.TIMESERIES,
                        title="Gemini API Latency (ms)",
                        title_size="16",
                        title_align="left",
                        show_legend=True,
                        legend_layout="auto",
                        legend_columns=["avg", "min", "max"],
                        requests=[
                            TimeseriesWidgetRequest(
                                queries=[
                                    FormulaAndFunctionMetricQueryDefinition(
                                        data_source=FormulaAndFunctionMetricDataSource.METRICS,
                                        name="query1",
                                        query="avg:radiology_summarizer.gemini.latency_ms{*}"
                                    )
                                ],
                                response_format="timeseries",
                                style={
                                    "palette": "dog_classic",
                                    "line_type": "solid",
                                    "line_width": "normal"
                                },
                                display_type="line"
                            )
                        ]
                    )
                ),
                
                # TTS API Latency
                Widget(
                    definition=TimeseriesWidgetDefinition(
                        type=TimeseriesWidgetDefinitionType.TIMESERIES,
                        title="ElevenLabs TTS Latency (ms)",
                        title_size="16",
                        title_align="left",
                        show_legend=True,
                        requests=[
                            TimeseriesWidgetRequest(
                                queries=[
                                    FormulaAndFunctionMetricQueryDefinition(
                                        data_source=FormulaAndFunctionMetricDataSource.METRICS,
                                        name="query1",
                                        query="avg:radiology_summarizer.tts.latency_ms{*}"
                                    )
                                ],
                                response_format="timeseries",
                                display_type="line"
                            )
                        ]
                    )
                ),
                
                # Critical Cases Count
                Widget(
                    definition=TimeseriesWidgetDefinition(
                        type=TimeseriesWidgetDefinitionType.TIMESERIES,
                        title="Critical Cases Detected",
                        title_size="16",
                        title_align="left",
                        show_legend=True,
                        requests=[
                            TimeseriesWidgetRequest(
                                queries=[
                                    FormulaAndFunctionMetricQueryDefinition(
                                        data_source=FormulaAndFunctionMetricDataSource.METRICS,
                                        name="query1",
                                        query="sum:radiology_summarizer.critical_cases{*}"
                                    )
                                ],
                                response_format="timeseries",
                                display_type="bars",
                                style={
                                    "palette": "warm"
                                }
                            )
                        ]
                    )
                ),
                
                # Error Count
                Widget(
                    definition=TimeseriesWidgetDefinition(
                        type=TimeseriesWidgetDefinitionType.TIMESERIES,
                        title="Error Count",
                        title_size="16",
                        title_align="left",
                        show_legend=True,
                        requests=[
                            TimeseriesWidgetRequest(
                                queries=[
                                    FormulaAndFunctionMetricQueryDefinition(
                                        data_source=FormulaAndFunctionMetricDataSource.METRICS,
                                        name="query1",
                                        query="sum:radiology_summarizer.errors{*}.as_count()"
                                    )
                                ],
                                response_format="timeseries",
                                display_type="bars",
                                style={
                                    "palette": "red"
                                }
                            )
                        ]
                    )
                ),
                
                # API Success Rate
                Widget(
                    definition=TimeseriesWidgetDefinition(
                        type=TimeseriesWidgetDefinitionType.TIMESERIES,
                        title="API Success Rate (%)",
                        title_size="16",
                        title_align="left",
                        show_legend=True,
                        requests=[
                            TimeseriesWidgetRequest(
                                queries=[
                                    FormulaAndFunctionMetricQueryDefinition(
                                        data_source=FormulaAndFunctionMetricDataSource.METRICS,
                                        name="successes",
                                        query="sum:radiology_summarizer.gemini.calls{success:true}.as_count()"
                                    ),
                                    FormulaAndFunctionMetricQueryDefinition(
                                        data_source=FormulaAndFunctionMetricDataSource.METRICS,
                                        name="total",
                                        query="sum:radiology_summarizer.gemini.calls{*}.as_count()"
                                    )
                                ],
                                formulas=[{"formula": "(successes / total) * 100"}],
                                response_format="timeseries",
                                display_type="line"
                            )
                        ]
                    )
                )
            ]
        )
        
        response = api_instance.create_dashboard(body=dashboard)
        print(f"✅ Dashboard created successfully!")
        print(f"   URL: https://app.datadoghq.com/dashboard/{response.id}")
        return response.id


def create_critical_case_monitor():
    """Create a monitor for critical urgency cases"""
    
    api_key = os.getenv("DATADOG_API_KEY")
    app_key = os.getenv("DATADOG_APP_KEY")
    site = os.getenv("DATADOG_SITE", "datadoghq.com")
    
    configuration = Configuration()
    configuration.api_key["apiKeyAuth"] = api_key
    configuration.api_key["appKeyAuth"] = app_key
    configuration.server_variables["site"] = site
    
    with ApiClient(configuration) as api_client:
        api_instance = MonitorsApi(api_client)
        
        monitor = Monitor(
            name="Radiology Summarizer - Critical Case Detected",
            type=MonitorType.METRIC_ALERT,
            query="sum(last_5m):sum:radiology_summarizer.critical_cases{*} > 0",
            message="""
🚨 **Critical Radiology Case Detected**

A radiology report with CRITICAL urgency has been processed.

**Actions Required:**
1. Review the case immediately
2. Verify clinical correlation
3. Ensure appropriate clinical team notification

**Details:**
- Service: Radiology Summarizer
- Urgency Level: Critical
- Detection Time: {{last_triggered_at}}

{{#is_alert}}
A critical finding requires immediate attention!
{{/is_alert}}

@slack-alerts @pagerduty
            """.strip(),
            tags=["service:radiology-summarizer", "urgency:critical"],
            priority=1
        )
        
        response = api_instance.create_monitor(body=monitor)
        print(f"✅ Critical case monitor created!")
        print(f"   Monitor ID: {response.id}")
        return response.id


def create_error_rate_monitor():
    """Create a monitor for high error rates"""
    
    api_key = os.getenv("DATADOG_API_KEY")
    app_key = os.getenv("DATADOG_APP_KEY")
    site = os.getenv("DATADOG_SITE", "datadoghq.com")
    
    configuration = Configuration()
    configuration.api_key["apiKeyAuth"] = api_key
    configuration.api_key["appKeyAuth"] = app_key
    configuration.server_variables["site"] = site
    
    with ApiClient(configuration) as api_client:
        api_instance = MonitorsApi(api_client)
        
        monitor = Monitor(
            name="Radiology Summarizer - High Error Rate",
            type=MonitorType.METRIC_ALERT,
            query="sum(last_5m):sum:radiology_summarizer.errors{*}.as_count() > 3",
            message="""
⚠️ **High Error Rate in Radiology Summarizer**

The radiology summarizer is experiencing an elevated error rate.

**Possible Causes:**
- API rate limits
- Service outages (Gemini, ElevenLabs)
- Invalid input data
- Network issues

**Actions Required:**
1. Check API service status
2. Review recent error logs
3. Verify API keys and quotas
4. Check application logs

**Error Count:** {{value}}

@slack-engineering
            """.strip(),
            tags=["service:radiology-summarizer", "alert:error-rate"],
            priority=2
        )
        
        response = api_instance.create_monitor(body=monitor)
        print(f"✅ Error rate monitor created!")
        print(f"   Monitor ID: {response.id}")
        return response.id


def create_latency_monitor():
    """Create a monitor for high API latency"""
    
    api_key = os.getenv("DATADOG_API_KEY")
    app_key = os.getenv("DATADOG_APP_KEY")
    site = os.getenv("DATADOG_SITE", "datadoghq.com")
    
    configuration = Configuration()
    configuration.api_key["apiKeyAuth"] = api_key
    configuration.api_key["appKeyAuth"] = app_key
    configuration.server_variables["site"] = site
    
    with ApiClient(configuration) as api_client:
        api_instance = MonitorsApi(api_client)
        
        monitor = Monitor(
            name="Radiology Summarizer - High Latency",
            type=MonitorType.METRIC_ALERT,
            query="avg(last_5m):avg:radiology_summarizer.gemini.latency_ms{*} > 5000",
            message="""
⏱️ **High Latency Detected**

API response times are elevated.

**Average Latency:** {{value}}ms
**Threshold:** 5000ms

**Actions:**
1. Check API service health
2. Review network connectivity
3. Consider rate limiting

@slack-engineering
            """.strip(),
            tags=["service:radiology-summarizer", "alert:latency"],
            priority=3
        )
        
        response = api_instance.create_monitor(body=monitor)
        print(f"✅ Latency monitor created!")
        print(f"   Monitor ID: {response.id}")
        return response.id


def main():
    print("🚀 Setting up Datadog observability for Radiology Summarizer")
    print("=" * 60)
    
    try:
        print("\n0. Validating API keys...")
        validate_datadog_keys()
        
        print("\n1. Creating Dashboard...")
        dashboard_id = create_dashboard()
        
        print("\n2. Creating Critical Case Monitor...")
        critical_monitor_id = create_critical_case_monitor()
        
        print("\n3. Creating Error Rate Monitor...")
        error_monitor_id = create_error_rate_monitor()
        
        print("\n4. Creating Latency Monitor...")
        latency_monitor_id = create_latency_monitor()
        
        print("\n" + "=" * 60)
        print("✅ Datadog setup complete!")
        print("\nNext steps:")
        print("1. View your dashboard at: https://app.datadoghq.com")
        print("2. Run the app to start sending metrics")
        print("3. Test critical alert by processing a critical case")
        print("=" * 60)
        
    except Exception as e:
        error_msg = str(e)
        print(f"\n❌ Error setting up Datadog: {error_msg}")
        
        # Check for specific error types
        if "403" in error_msg or "Forbidden" in error_msg:
            print("\n🔒 403 Forbidden Error - This usually means:")
            print("   1. Invalid API Key or App Key")
            print("   2. Insufficient permissions on your API/App keys")
            print("   3. Wrong Datadog site/region configuration")
            print("\n📋 How to fix:")
            print("   1. Verify your API keys in .env file:")
            print("      - DATADOG_API_KEY should be from: Organization Settings → API Keys")
            print("      - DATADOG_APP_KEY should be from: Organization Settings → Application Keys")
            print("   2. Check key permissions:")
            print("      - App Key needs 'Dashboards Write' and 'Monitors Write' permissions")
            print("      - Go to: Organization Settings → Application Keys → Edit your key")
            print("   3. Verify your Datadog site (if not US):")
            print("      - Add DATADOG_SITE=datadoghq.eu (for EU) or datadoghq.com (for US)")
            print("      - Default is datadoghq.com")
        elif "401" in error_msg or "Unauthorized" in error_msg:
            print("\n🔐 401 Unauthorized Error:")
            print("   - Your API Key or App Key is invalid or expired")
            print("   - Generate new keys from Datadog dashboard")
        elif "DATADOG_API_KEY" in error_msg or "DATADOG_APP_KEY" in error_msg:
            print("\n🔑 Missing API Keys:")
            print("   - Make sure your .env file contains both keys")
            print("   - Format: DATADOG_API_KEY=your_key_here")
            print("   - Format: DATADOG_APP_KEY=your_app_key_here")
        else:
            print("\n🔧 General Troubleshooting:")
            print("   - Verify DATADOG_API_KEY and DATADOG_APP_KEY in .env")
            print("   - Check that you have permissions to create dashboards/monitors")
            print("   - Ensure Datadog API client is installed: pip install datadog-api-client")
            print("   - Try testing your keys manually in Datadog dashboard")
        
        print("\n💡 Quick Test:")
        print("   Try accessing: https://app.datadoghq.com/api/v1/validate")
        print("   With your API and App keys to verify they work")


if __name__ == "__main__":
    main()
