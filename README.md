# MCP JMeter and Dynatrace Integration Platform

This project provides a robust integration layer leveraging the Model Context Protocol (MCP) to seamlessly connect AI agents with **Apache JMeter** (for load testing) and **Dynatrace** (for real-time application performance monitoring).

## 1. MCP Fundamentals & Architecture

### What is MCP?
The **Model Context Protocol (MCP)** is an open standard designed to simplify how AI models connect to external data sources and tools. Instead of building custom integrations for every API, MCP standardizes the communication, allowing an AI to securely request context, read data, or trigger actions in external systems.

### Architecture of this Project
```mermaid
graph LR
    A[AI Agent / LLM] <-->|MCP Protocol (stdio)| B(MCP Python Server)
    B -->|Subprocess CLI| C[Apache JMeter]
    B -->|REST API v2| D[Dynatrace]
    
    C -.->|Load/Traffic| E[Target Application]
    E -.->|Telemetry| D
```

1. **Client (AI)**: An LLM client (like Claude Desktop or a custom LangChain/CrewAI agent) connects to our Python server.
2. **Server (`mcp_server.py`)**: Built using `mcp.server.fastmcp`, exposing tools via the `stdio` transport.
3. **Tool 1: JMeter**: Executes local `.jmx` test plans via the command line interface to generate load on a target application.
4. **Tool 2: Dynatrace**: Queries the Dynatrace metrics API using an API token to retrieve real-time performance telemetry.

---

## 2. Initial Setup

### Prerequisites
- **Python 3.12 or 3.13** (Note: Python 3.14 is currently too new and lacks pre-built binaries for some data science libraries like numpy, which CrewAI depends on. If you use 3.14, you will need C++ Build Tools installed).
- **Apache JMeter**: Installed and available on your system.
- **Dynatrace Account**: You need a Tenant URL and an API Token with `metrics.read` permission.

### Installation

1. **Navigate to the project directory:**
   ```bash
   cd "d:\Akarsh\Akarsh Projects\YCCE Projects\MCP_Jmeter_dyntrace"
   ```

2. **Create and Activate a Virtual Environment:**
   For Windows:
   ```powershell
   py -3.12 -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
   For Mac/Linux:
   ```bash
   python3.12 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies:**
   With the virtual environment active, install the required packages:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment Variables:**
   Copy the example environment file and update it with your credentials.
   ```bash
   cp .env.example .env
   ```
   Edit `.env` to include your:
   - `DYNATRACE_TENANT_URL`
   - `DYNATRACE_API_TOKEN`
   - `JMETER_BIN_PATH` (if `jmeter` is not in your system PATH)

---

## 3. Integrating MCP with JMeter and Dynatrace

This custom MCP server registers two main tools that the AI can call dynamically.

### Tool: `run_jmeter_test`
- **Purpose**: Triggers a performance test.
- **How it works**: Uses Python's `subprocess` to call the JMeter CLI in non-GUI mode (`-n -t <plan.jmx> -l <output.csv>`).
- **Use Case**: An AI agent decides to run a baseline test before deploying a new feature.

### Tool: `get_dynatrace_metrics`
- **Purpose**: Fetches real-time observability data.
- **How it works**: Makes a GET request to the Dynatrace Metrics API v2 (`/api/v2/metrics/query`) using a provided metric selector.
- **Use Case**: After running a JMeter test, the AI queries Dynatrace to see if the CPU usage spiked on the target servers.

---

## 4. Execution Workflow: Project Work

This is how an AI agent uses this project end-to-end:

1. **Server Initialization**: 
   The user starts the MCP server or configures an MCP client (e.g., Claude Desktop config) to launch `python mcp_server.py`.
   
2. **Agent Prompting**: 
   The user asks the AI: *"Run the sample test plan and check the CPU usage on Dynatrace."*

3. **Action 1: Trigger Load**:
   The AI calls the `run_jmeter_test` tool, passing `sample_test.jmx` as an argument.
   The MCP server executes the JMeter test locally and returns the execution logs.

4. **Action 2: Wait & Gather Metrics**:
   The AI (knowing tests take time to reflect in telemetry) might wait briefly, then calls `get_dynatrace_metrics` with the selector `builtin:host.cpu.usage:merge(0):avg`.
   The MCP server fetches the data from Dynatrace and returns it to the AI.

5. **Analysis**:
   The AI analyzes the JMeter success logs alongside the Dynatrace CPU metrics and presents a comprehensive performance report to the user.

---

## 5. Running the AI Orchestrator (CrewAI)

We have built an autonomous AI workflow using **CrewAI**. The agent acts as a Senior Performance Engineer, dynamically connecting to the `mcp_server.py` to use its tools.

1. **Ensure your API key is set**:
   Open `.env` and configure your `XAI_API_KEY` for Grok.
2. **Run the orchestrator**:
   ```bash
   python crew_orchestrator.py
   ```
3. **Observe the magic**:
   The terminal will show the CrewAI agent "thinking", discovering the MCP tools (`run_jmeter_test`, `get_dynatrace_metrics`), executing them sequentially, and outputting a final markdown report.

## Running the Server Manually

To test the server locally (or connect it via standard input/output streams to other clients like Claude Desktop):
```bash
python mcp_server.py
```
*(Note: Since it uses `stdio` transport, you will not see typical web server logs. It expects JSON-RPC messages via standard input.)*
