import os
import subprocess
import requests
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

# Load environment variables from .env file
load_dotenv()

# Initialize the FastMCP server
mcp = FastMCP("JMeter Dynatrace Integration Server")

# Retrieve Configuration
DYNATRACE_TENANT_URL = os.getenv("DYNATRACE_TENANT_URL", "")
DYNATRACE_API_TOKEN = os.getenv("DYNATRACE_API_TOKEN", "")
JMETER_BIN_PATH = os.getenv("JMETER_BIN_PATH", "jmeter")


@mcp.tool()
def run_jmeter_test(test_plan_path: str, output_csv_path: str = "result.csv") -> str:
    """
    Executes a JMeter test plan locally using the CLI.
    
    Args:
        test_plan_path: Absolute or relative path to the .jmx file.
        output_csv_path: Path where JMeter should save the results (default: result.csv).
        
    Returns:
        A string indicating success or the error output from JMeter.
    """
    if not os.path.exists(test_plan_path):
        return f"Error: Test plan not found at '{test_plan_path}'"

    command = [
        JMETER_BIN_PATH,
        "-n",  # Non-GUI mode
        "-t", test_plan_path,
        "-l", output_csv_path
    ]

    try:
        # Run the JMeter process
        result = subprocess.run(command, capture_output=True, text=True, check=True)
        return f"JMeter test completed successfully.\nOutput saved to: {output_csv_path}\n\nJMeter Log:\n{result.stdout}"
    except subprocess.CalledProcessError as e:
        return f"JMeter test failed with exit code {e.returncode}.\nError Output:\n{e.stderr}"
    except Exception as e:
        return f"An unexpected error occurred while trying to run JMeter: {str(e)}"


@mcp.tool()
def get_dynatrace_metrics(metric_selector: str = "builtin:host.cpu.usage:merge(0):avg") -> str:
    """
    Fetches performance metrics from the Dynatrace v2 API.
    
    Args:
        metric_selector: The Dynatrace metric selector query (default: average CPU usage).
        
    Returns:
        A JSON string containing the metric data or an error message.
    """
    if not DYNATRACE_TENANT_URL or not DYNATRACE_API_TOKEN:
        return "Error: Dynatrace credentials (DYNATRACE_TENANT_URL, DYNATRACE_API_TOKEN) are not set in the environment."

    headers = {
        "Authorization": f"Api-Token {DYNATRACE_API_TOKEN}",
        "Accept": "application/json"
    }

    url = f"{DYNATRACE_TENANT_URL.rstrip('/')}/api/v2/metrics/query"
    params = {
        "metricSelector": metric_selector,
        "resolution": "Inf" # Fetch aggregated data for the timeframe
    }

    try:
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        
        data = response.json()
        
        # Simple extraction of the data points for better readability
        # If the LLM needs raw JSON, it can parse the output, but a text summary is often better.
        result_text = f"Dynatrace Metric: {metric_selector}\n"
        
        if 'result' in data and data['result']:
            for res in data['result']:
                if 'data' in res and res['data']:
                    for dp in res['data']:
                        values = dp.get('values', [])
                        result_text += f"- Data points: {values}\n"
        else:
            result_text += "No data returned for this metric."
            
        return result_text
        
    except requests.exceptions.RequestException as e:
        return f"Error connecting to Dynatrace API: {str(e)}"


if __name__ == "__main__":
    # Start the FastMCP server with stdio transport
    print("Starting JMeter & Dynatrace MCP Server...")
    mcp.run(transport="stdio")
