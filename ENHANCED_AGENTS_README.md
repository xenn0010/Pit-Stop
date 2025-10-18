# Enhanced Agent System - PitStop

## Overview

PitStop's agents have been enhanced with three major capabilities:

1. **Tool Calling** - Agents can use tools for file operations, code execution, and more
2. **Multi-Step Planning** - Agents can break down complex goals into executable steps
3. **Agent-to-Agent Communication** - Agents can collaborate by sending messages

## Quick Start Walkthrough

### Step 1: Set Up Environment

```bash
# 1. Create .env file with your API keys
cat > .env << EOF
OPENAI_API_KEY=sk-your-key-here
ANTHROPIC_API_KEY=sk-ant-your-key-here
GEMINI_API_KEY=your-gemini-key-here
EOF

# 2. Install dependencies (already done if you're running tests)
pip install openai anthropic google-generativeai python-dotenv
```

### Step 2: Verify Providers Work

```bash
# Test all three providers with real APIs
pytest tests/test_real_providers.py -v

# Expected output:
# ✓ test_openai_real_api PASSED
# ✓ test_anthropic_real_api PASSED
# ✓ test_gemini_real_api PASSED
# ✓ test_all_providers_comparison PASSED
```

### Step 3: Test Enhanced Agent Capabilities

```bash
# Test tool calling, planning, and communication
pytest tests/test_enhanced_agents.py -v

# Expected: 5 tests pass showing:
# - Tool calling works
# - Agent communication works
# - Multi-step planning works
# - Tool registry works
# - Enhanced agents with tools work
```

### Step 4: Run End-to-End Demo

```bash
# Run complete enhanced migration demo
python examples/enhanced_migration_demo.py

# This demonstrates:
# - 7 production-ready tools
# - Multi-step planning with dependencies
# - Agent-to-agent communication
# - Daytona sandbox integration (optional)
```

### Step 5: Enable Real AI in Your Workflow

**Option A: Use environment variable**
```bash
export PITSTOP_FORCE_REAL_APIS=1
python -m pitstop.core.cli sample_config.yaml
```

**Option B: Set in agent metadata**
```yaml
# In your config.yaml
- agent_type: "analysis.static"
  provider:
    provider_type: "anthropic"
    model: "claude-3-5-sonnet-20241022"
    api_key_env: "ANTHROPIC_API_KEY"
  metadata:
    use_real_llm: "true"  # <-- Enable real AI here
```

### What You Get

✅ **7 Production-Ready Tools:**
- File operations (read, write, list)
- Code execution in sandbox
- Code search and formatting
- JSON parsing and validation

✅ **Real AI Integration:**
- OpenAI (GPT-4o, GPT-3.5-turbo, o3)
- Anthropic (Claude 3.5 Sonnet, Claude Haiku)
- Gemini (2.0 Flash, 1.5 Pro)

✅ **Advanced Capabilities:**
- Multi-step planning with dependency tracking
- Agent-to-agent communication with priority queues
- Sandbox isolation with Daytona
- LLM-powered analysis and code generation

## Architecture

### Core Components

#### 1. Tool System (`src/pitstop/core/tools.py`)

- **ToolRegistry**: Central registry for all available tools
- **BaseTool**: Base class for creating custom tools
- **ToolCall/ToolResult**: Data structures for tool invocation

**Built-in Tools** (`src/pitstop/tools/builtin_tools.py`):
- `read_file` - Read files from filesystem or sandbox
- `write_file` - Write files to filesystem or sandbox
- `list_files` - List directory contents
- `execute_code` - Execute code in Daytona sandbox
- `search_code` - Search for code patterns
- `parse_json` - Parse and validate JSON
- `format_code` - Format code according to standards

#### 2. Planning System (`src/pitstop/core/planning.py`)

- **ExecutionPlan**: Multi-step plan with dependencies
- **PlanStep**: Individual step with type (analysis, action, validation, etc.)
- **PlanningEngine**: Generates plans from high-level goals

**Step Types**:
- `ANALYSIS` - Analyze code or data
- `DECISION` - Make strategic decisions
- `ACTION` - Execute tools or operations
- `VALIDATION` - Validate results
- `COMMUNICATION` - Inter-agent messaging

#### 3. Communication System (`src/pitstop/core/agent_comm.py`)

- **CommunicationHub**: Central message router
- **AgentMailbox**: Message inbox/outbox for each agent
- **AgentMessage**: Message structure with priority and TTL

**Message Types**:
- `REQUEST` - Request-response pattern
- `RESPONSE` - Response to a request
- `NOTIFICATION` - One-way notification
- `QUERY` - Query for information
- `COMMAND` - Command to execute
- `STATUS_UPDATE` - Status update broadcast

## Enhanced Base Agent

The `BaseAgent` class (`src/pitstop/agents/base.py`) now includes:

### New Methods

```python
async def call_tool(context, tool_name, **kwargs)
```
Call a registered tool by name

```python
async def send_message(context, to_agent, subject, payload)
```
Send a message to another agent

```python
async def create_plan(context, goal)
```
Create a multi-step execution plan

```python
async def execute_plan_step(context, step)
```
Execute a single plan step

```python
async def analyze(context, step)
```
Custom analysis logic (override in subclasses)

```python
async def decide(context, step)
```
Custom decision logic (override in subclasses)

```python
async def validate(context, step)
```
Custom validation logic (override in subclasses)

### Enhanced AgentContext

The context now includes:
- `tool_registry` - Access to registered tools
- `planning_engine` - Access to planning system
- `communication_hub` - Access to message routing
- `sandbox` - Optional Daytona sandbox instance
- `agent_id` - Unique agent identifier

## Usage Examples

### 1. Using Tools

```python
class MyAgent(BaseAgent):
    async def handle(self, context: AgentContext) -> Dict[str, Any]:
        # Read a file
        result = await self.call_tool(
            context,
            "read_file",
            file_path="/path/to/file.py"
        )

        # Execute code in sandbox
        exec_result = await self.call_tool(
            context,
            "execute_code",
            code="print('Hello')",
            language="python"
        )

        return {"result": result}
```

### 2. Creating Plans

```python
class PlanningAgent(BaseAgent):
    async def handle(self, context: AgentContext) -> Dict[str, Any]:
        # Create a multi-step plan
        plan = await self.create_plan(
            context,
            goal="Analyze and migrate legacy code"
        )

        # Execute each step
        results = {}
        for step in plan.steps:
            step_result = await self.execute_plan_step(context, step)
            results[step.step_id] = step_result

        return {"plan_results": results}
```

### 3. Agent Communication

```python
class CollaborativeAgent(BaseAgent):
    async def handle(self, context: AgentContext) -> Dict[str, Any]:
        # Request analysis from analysis agent
        response = await self.send_message(
            context,
            to_agent="analysis_agent",
            subject="Code Analysis Request",
            payload={"files": ["app.py"]}
        )

        # Use the analysis results
        analysis = response.get("analysis", {})
        return {"analysis": analysis}
```

### 4. Custom Tool Creation

```python
from pitstop.core.tools import BaseTool

class CustomTool(BaseTool):
    name = "my_custom_tool"
    description = "Does something custom"
    category = "custom"

    async def execute(self, param1: str, param2: int) -> Dict[str, Any]:
        # Tool implementation
        result = f"Processed {param1} with {param2}"
        return {"success": True, "result": result}

# Register the tool
from pitstop.core.tools import get_tool_registry
registry = get_tool_registry()
registry.register(CustomTool())
```

## Integration with Daytona

All tools that support sandbox operations check for `context.sandbox`:

```python
if context.sandbox:
    # Use Daytona sandbox
    files = sandbox.fs.list_files("/")
    result = sandbox.process.code_run("print('test')")
else:
    # Use local filesystem
    files = os.listdir(".")
```

## Enabling Real AI Providers

PitStop supports three real AI providers: **OpenAI**, **Anthropic**, and **Gemini**.

### Configuration

1. **Set up environment variables** in `.env`:

```bash
OPENAI_API_KEY=sk-your-openai-key
ANTHROPIC_API_KEY=sk-ant-your-anthropic-key
GEMINI_API_KEY=your-gemini-key
```

2. **Enable real APIs** using either method:

**Method 1: Agent metadata**
```yaml
# In your config.yaml
- agent_type: "analysis.static"
  provider:
    provider_type: "anthropic"
    model: "claude-3-5-sonnet-20241022"
    api_key_env: "ANTHROPIC_API_KEY"
  metadata:
    use_real_llm: "true"
```

**Method 2: Environment variable**
```bash
export PITSTOP_FORCE_REAL_APIS=1
python -m pitstop.core.cli config.yaml
```

### Supported Models

**OpenAI:**
- `gpt-4o` - GPT-4 Omni (recommended for complex tasks)
- `gpt-3.5-turbo` - Faster, cost-effective
- `o3` - Advanced reasoning model

**Anthropic:**
- `claude-3-5-sonnet-20241022` - Balanced performance
- `claude-haiku-4-5-2025100` - Fast, efficient

**Gemini:**
- `gemini-2.0-flash-exp` - Latest experimental model
- `gemini-1.5-pro` - Production-ready

### Testing Real Providers

Test individual providers:

```bash
# Test OpenAI
pytest tests/test_real_providers.py::test_openai_real_api -v

# Test Anthropic
pytest tests/test_real_providers.py::test_anthropic_real_api -v

# Test Gemini
pytest tests/test_real_providers.py::test_gemini_real_api -v

# Test all providers
pytest tests/test_real_providers.py -v
```

Test configuration resolution:

```bash
pytest tests/test_providers_with_orchestrator.py -v
```

### Real AI Workflow Example

Here's an end-to-end example using real AI:

```python
import os
from dotenv import load_dotenv
from pitstop.core.config import ProviderConfig
from pitstop.providers.anthropic import AnthropicProvider

# Load API keys
load_dotenv()

# Configure provider
config = ProviderConfig(
    provider_type="anthropic",
    model="claude-3-5-sonnet-20241022",
    api_key_env="ANTHROPIC_API_KEY"
)

# Create provider
provider = AnthropicProvider(config)

# Analyze COBOL code with real AI
cobol_code = """
       IDENTIFICATION DIVISION.
       PROGRAM-ID. HELLO.
       PROCEDURE DIVISION.
           DISPLAY 'Hello, World!'.
           STOP RUN.
"""

prompt = f"""Analyze this COBOL code and suggest a Python equivalent:

{cobol_code}

Provide a brief analysis and Python code."""

# Get AI response
response = await provider.complete(prompt)
print(response)
```

**Output:**
```
The COBOL program is a simple "Hello, World!" application.
Here's the Python equivalent:

```python
def main():
    print("Hello, World!")

if __name__ == "__main__":
    main()
```

The Python version is more concise and uses the standard print()
function instead of COBOL's DISPLAY statement.
```

### Verification

Confirm all providers are working:

```bash
pytest tests/test_real_providers.py::test_all_providers_comparison -v -s
```

Expected output:
```
Prompt: What is 2+2? Answer with just the number.

Responses:
  OpenAI: 4
  Anthropic: 4
  Gemini: 4

[PASS] All providers working and responding correctly!
```

## Testing

Run the enhanced agent tests:

```bash
pytest tests/test_enhanced_agents.py -v
```

Run the demo:

```bash
python examples/enhanced_migration_demo.py
```

## Example Output

```
======================================================================
PITSTOP ENHANCED AGENT DEMONSTRATION
======================================================================

[1/6] Initializing infrastructure...
  [OK] Tool registry initialized
  [OK] Planning engine initialized
  [OK] Communication hub initialized
  [OK] 7 tools registered

[2/6] Loading legacy code...
  [OK] Loaded 1 legacy file (679 bytes)

[3/6] Creating enhanced analysis agent...
  [OK] Analysis agent created

[4/6] Running enhanced code analysis...
  [OK] Analysis complete:
    - Files analyzed: 1
    - Total lines: 23
    - Analysis type: enhanced_with_planning

[5/6] Creating enhanced rewrite agent...
  [OK] Rewrite agent created

[6/6] Generating modern code...
  [OK] Code generation complete:
    - Files generated: 1
    - Plan executed: True
    - Steps completed: 0

Enhanced Features Demonstrated:
  [OK] Tool calling (file operations, code execution)
  [OK] Multi-step planning (analysis, generation, validation)
  [OK] Agent-to-agent communication
  [OK] Daytona sandbox integration
  [OK] LLM provider integration (when configured)
```

## Next Steps

1. **Add More Tools**: Create domain-specific tools for your use case
2. **Enhance Planning**: Integrate LLM-based planning for dynamic decomposition
3. **Add Tool Schemas for LLMs**: Export tool schemas for OpenAI/Anthropic function calling
4. **Implement Request-Response Handlers**: Add automatic response handling for agent messages
5. **Add Tool Permissions**: Implement permission system for sensitive operations

## API Reference

See the source code documentation in:
- `src/pitstop/core/tools.py` - Tool system
- `src/pitstop/core/planning.py` - Planning system
- `src/pitstop/core/agent_comm.py` - Communication system
- `src/pitstop/agents/base.py` - Enhanced base agent
- `src/pitstop/tools/builtin_tools.py` - Built-in tools
