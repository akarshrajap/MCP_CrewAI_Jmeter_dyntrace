import os
import sys
from dotenv import load_dotenv
from crewai import Agent, Task, Crew, Process, LLM
from crewai.mcp import MCPServerStdio

# Load environment variables
load_dotenv()

# Verify that XAI_API_KEY is present
if not os.getenv("XAI_API_KEY"):
    print("Warning: XAI_API_KEY is not set. Please set it in your .env file to use Grok.")

# Initialize the Grok LLM
grok_llm = LLM(
    model="xai/grok-beta",
    api_key=os.getenv("XAI_API_KEY"),
    base_url="https://api.x.ai/v1"
)

# Define the local MCP server we want to connect to.
# We point to the same Python executable running this script to ensure dependencies are matched.
mcp_server_config = MCPServerStdio(
    command=sys.executable,  # e.g., 'python'
    args=["mcp_server.py"],
    env={**os.environ}
)

# 1. Define the Agent
performance_engineer = Agent(
    role="Senior Performance Engineer",
    goal="Ensure the system can handle load by running tests and analyzing telemetry",
    backstory=(
        "You are an expert Performance Engineer. "
        "Your job is to run load tests using JMeter and monitor system performance using Dynatrace. "
        "You can execute JMeter tests via your MCP tools and gather telemetry metrics to provide insightful reports."
    ),
    verbose=True,
    llm=grok_llm, # Use Grok API
    mcps=[mcp_server_config] # Connect the MCP Server directly to the agent
)

# 2. Define Tasks
# Task A: Run the JMeter Load Test
run_load_test_task = Task(
    description=(
        "Run a JMeter performance test using the sample test plan 'sample_test.jmx'. "
        "Use your available MCP tools to execute the test. Wait until the test completes and note any errors."
    ),
    expected_output="A summary of the JMeter test execution, indicating whether it succeeded or failed based on the logs.",
    agent=performance_engineer
)

# Task B: Analyze Metrics from Dynatrace
analyze_metrics_task = Task(
    description=(
        "After the load test completes, use your MCP tools to fetch the CPU usage metrics from Dynatrace. "
        "The default metric selector is 'builtin:host.cpu.usage:merge(0):avg'. "
        "Analyze the returned metric data points. Provide a final comprehensive report detailing the "
        "JMeter execution status and the observed CPU performance during the test window."
    ),
    expected_output="A final performance report detailing both the JMeter test results and Dynatrace telemetry analysis.",
    agent=performance_engineer,
    dependencies=[run_load_test_task] # Ensure metrics are checked after the test runs
)

# 3. Define the Crew
performance_crew = Crew(
    agents=[performance_engineer],
    tasks=[run_load_test_task, analyze_metrics_task],
    process=Process.sequential,
    verbose=True
)

if __name__ == "__main__":
    print("Initializing CrewAI Performance Orchestration...")
    print("Connecting to local MCP server...")
    
    # Execute the crew workflow
    result = performance_crew.kickoff()
    
    print("\n" + "="*50)
    print("FINAL PERFORMANCE REPORT")
    print("="*50)
    print(result)
