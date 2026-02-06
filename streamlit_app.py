import streamlit as st
import asyncio
import json
import time
import pandas as pd
import plotly.express as px
from datetime import datetime
from typing import Dict, Any, List
import sys
import os

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from agents.planner import PlannerAgent
from agents.executor import ExecutorAgent
from agents.verifier import VerifierAgent
from tools.tool_registry import tool_registry
from config.settings import settings, LLMProvider

# Page configuration
st.set_page_config(
    page_title="AI Operations Assistant",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1E88E5;
        text-align: center;
        margin-bottom: 2rem;
    }
    .agent-card {
        background-color: #f0f2f6;
        padding: 1.5rem;
        border-radius: 10px;
        margin-bottom: 1rem;
        border-left: 5px solid #1E88E5;
    }
    .success-card {
        border-left: 5px solid #4CAF50;
    }
    .warning-card {
        border-left: 5px solid #FF9800;
    }
    .error-card {
        border-left: 5px solid #F44336;
    }
    .tool-card {
        background-color: #e8f4fd;
        padding: 1rem;
        border-radius: 8px;
        margin: 0.5rem 0;
    }
    .step-indicator {
        display: flex;
        justify-content: space-between;
        margin: 2rem 0;
    }
    .step {
        text-align: center;
        flex: 1;
        padding: 0.5rem;
    }
    .step.active {
        background-color: #1E88E5;
        color: white;
        border-radius: 5px;
    }
    .step.completed {
        background-color: #4CAF50;
        color: white;
        border-radius: 5px;
    }
    .data-table {
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'execution_history' not in st.session_state:
    st.session_state.execution_history = []
if 'current_task' not in st.session_state:
    st.session_state.current_task = None
if 'execution_result' not in st.session_state:
    st.session_state.execution_result = None
if 'is_running' not in st.session_state:
    st.session_state.is_running = False

class StreamlitAIOpsAssistant:
    """Streamlit wrapper for AI Operations Assistant"""
    
    def __init__(self):
        self.planner = PlannerAgent()
        self.executor = ExecutorAgent()
        self.verifier = VerifierAgent()
    
    async def execute_task(self, task: str) -> Dict[str, Any]:
        """Execute a task and return results"""
        try:
            # Planning phase
            plan = await self.planner.create_plan(task)
            
            # Execution phase
            results = await self.executor.execute_plan(plan)
            
            # Verification phase
            final_output = await self.verifier.verify_and_format(plan, results)
            
            return {
                "status": "success",
                "task": task,
                "plan": plan.model_dump(),
                "results": results,
                "output": final_output,
                "timestamp": datetime.now().isoformat(),
                "steps_completed": len([r for r in results if r["status"] == "completed"]),
                "steps_total": len(plan.steps)
            }
            
        except Exception as e:
            return {
                "status": "error",
                "task": task,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }

# Initialize assistant
assistant = StreamlitAIOpsAssistant()

def format_weather_data(weather_data: Dict) -> str:
    """Format weather data for display"""
    if not weather_data:
        return "No weather data available"
    
    # Handle both nested and flat structures
    city = weather_data.get('city') or (weather_data.get('location', {}).get('name') or 'Unknown')
    temperature = weather_data.get('temperature') or (weather_data.get('current', {}).get('temp_c') or 'N/A')
    condition = weather_data.get('condition') or (weather_data.get('current', {}).get('condition') or 'Unknown')
    humidity = weather_data.get('humidity') or (weather_data.get('current', {}).get('humidity') or 'N/A')
    wind_speed = weather_data.get('wind_speed') or (weather_data.get('current', {}).get('wind_kph') or 'N/A')
    feels_like = weather_data.get('feels_like') or (weather_data.get('current', {}).get('feelslike_c') or 'N/A')
    
    return f"""
    **Location**: {city}
    **Temperature**: {temperature}°C ({temperature}°F)
    **Condition**: {condition}
    **Humidity**: {humidity}%
    **Wind**: {wind_speed} km/h
    **Feels Like**: {feels_like}°C
    """

def format_repository_data(repo_data: Dict) -> str:
    """Format repository data for display"""
    if not repo_data:
        return "No repository data available"
    
    if 'repositories' in repo_data and isinstance(repo_data['repositories'], list):
        repos = repo_data['repositories']
        formatted = []
        for i, repo in enumerate(repos[:5], 1):  # Limit to 5 repos
            if isinstance(repo, dict):
                formatted.append(f"""
                **{i}. {repo.get('name', 'Unknown')}**
                - Description: {str(repo.get('description', 'No description'))[:100]}...
                - Stars: ⭐ {repo.get('stars', 0)}
                - Forks: 🍴 {repo.get('forks', 0)}
                - Language: {repo.get('language', 'Unknown')}
                - [Link]({repo.get('url', '#')})
                """)
        return "\n".join(formatted)
    elif isinstance(repo_data, dict) and 'name' in repo_data:
        return f"""
        **Repository**: {repo_data.get('name', 'Unknown')}
        - Description: {repo_data.get('description', 'No description')}
        - Stars: ⭐ {repo_data.get('stars', 0)}
        - Forks: 🍴 {repo_data.get('forks', 0)}
        - Language: {repo_data.get('language', 'Unknown')}
        """
    else:
        return "Repository data format not recognized"

def create_repositories_dataframe(repos_data):
    """Safely create DataFrame from repositories data"""
    if not repos_data:
        return pd.DataFrame()
    
    # Handle different data structures
    if isinstance(repos_data, list):
        # List of repositories
        df_data = []
        for repo in repos_data:
            if isinstance(repo, dict):
                df_data.append({
                    'name': repo.get('name', 'Unknown'),
                    'description': str(repo.get('description', ''))[:100] + '...',
                    'stars': repo.get('stars', 0),
                    'forks': repo.get('forks', 0),
                    'language': repo.get('language', 'Unknown'),
                    'url': repo.get('url', '')
                })
        return pd.DataFrame(df_data)
    elif isinstance(repos_data, dict):
        # Single repository or dict with repositories key
        if 'repositories' in repos_data and isinstance(repos_data['repositories'], list):
            return create_repositories_dataframe(repos_data['repositories'])
        else:
            # Single repository
            return pd.DataFrame([{
                'name': repos_data.get('name', 'Unknown'),
                'description': str(repos_data.get('description', ''))[:100] + '...',
                'stars': repos_data.get('stars', 0),
                'forks': repos_data.get('forks', 0),
                'language': repos_data.get('language', 'Unknown'),
                'url': repos_data.get('url', '')
            }])
    else:
        return pd.DataFrame()

def display_execution_progress(step: int, total_steps: int, phase: str):
    """Display execution progress"""
    progress = step / total_steps if total_steps > 0 else 0
    
    st.progress(progress)
    
    cols = st.columns(3)
    with cols[0]:
        st.metric("Current Phase", phase)
    with cols[1]:
        st.metric("Steps Completed", f"{step}/{total_steps}")
    with cols[2]:
        st.metric("Progress", f"{progress*100:.1f}%")

# Sidebar
with st.sidebar:
    st.image("https://img.icons8.com/color/96/000000/artificial-intelligence.png", width=100)
    st.title("🤖 AI Operations Assistant")
    
    # Configuration
    st.header("Configuration")
    
    # LLM Provider Selection
    provider_options = {
        "Gemini (Google)": LLMProvider.GEMINI.value,
        "OpenAI": LLMProvider.OPENAI.value
    }
    selected_provider = st.selectbox(
        "Select LLM Provider",
        list(provider_options.keys()),
        index=0 if settings.llm_provider == LLMProvider.GEMINI else 1
    )
    
    # API Status
    st.subheader("API Status")
    
    # Check GitHub
    github_status = "✅" if settings.github_token else "❌"
    st.write(f"GitHub API: {github_status}")
    
    # Check Weather API
    weather_status = "✅" if settings.weather_api_key else "❌"
    st.write(f"Weather API: {weather_status}")
    
    # Check LLM API
    if selected_provider == "Gemini (Google)":
        llm_status = "✅" if settings.gemini_api_key else "❌"
    else:
        llm_status = "✅" if settings.openai_api_key else "❌"
    st.write(f"LLM API ({selected_provider.split()[0]}): {llm_status}")
    
    # Available Tools
    st.header("🛠️ Available Tools")
    tools = tool_registry.list_tools()
    for tool_name, tool_info in tools.items():
        with st.expander(f"🔧 {tool_name.title()}"):
            st.write(f"**Description**: {tool_info['description']}")
            st.write("**Parameters**:")
            for param_name, param_info in tool_info['parameters'].items():
                st.write(f"- `{param_name}`: {param_info['description']} ({'Required' if param_info['required'] else 'Optional'})")
    
    # Execution History
    if st.session_state.execution_history:
        st.header("📋 History")
        history_items = list(reversed(st.session_state.execution_history[-5:]))
        for i, history_item in enumerate(history_items):
            task_text = history_item['task'][:50] + ("..." if len(history_item['task']) > 50 else "")
            if st.button(f"{task_text}", key=f"history_{i}"):
                st.session_state.current_task = history_item['task']
                st.session_state.execution_result = history_item

# Main content
st.markdown('<h1 class="main-header">🤖 AI Operations Assistant</h1>', unsafe_allow_html=True)

# Task input
task_input = st.text_area(
    "Enter your task:",
    placeholder="Example: Get weather in London and find trending Python repositories...",
    height=100,
    value=st.session_state.current_task or ""
)

col1, col2, col3 = st.columns(3)
with col1:
    execute_btn = st.button("🚀 Execute Task", type="primary", use_container_width=True)
with col2:
    clear_btn = st.button("🗑️ Clear", use_container_width=True)
with col3:
    example_btn = st.button("📚 Load Example", use_container_width=True)

if clear_btn:
    st.session_state.current_task = None
    st.session_state.execution_result = None
    st.rerun()

if example_btn:
    st.session_state.current_task = "Get weather in Tokyo and show me the top 3 trending Python repositories"
    st.rerun()

# Example tasks
st.subheader("💡 Example Tasks")
example_cols = st.columns(3)
example_tasks = [
    "Get weather in Paris and show trending JavaScript repositories",
    "Compare weather in New York and London",
    "Find AI projects with most stars on GitHub",
    "Get current weather and find related open-source projects",
    "Show me machine learning repositories and weather in San Francisco"
]

for i, example in enumerate(example_tasks):
    with example_cols[i % 3]:
        if st.button(example, key=f"example_{i}", use_container_width=True):
            st.session_state.current_task = example
            st.rerun()

if execute_btn and task_input:
    st.session_state.is_running = True
    st.session_state.current_task = task_input
    
    # Create tabs for different views
    tab1, tab2, tab3, tab4 = st.tabs(["🎯 Execution", "📊 Results", "📋 Plan", "🔧 Tools"])
    
    with tab1:
        st.header("Execution Progress")
        
        # Simulate execution with progress updates
        progress_placeholder = st.empty()
        status_placeholder = st.empty()
        details_placeholder = st.empty()
        
        # Execute the task
        with st.spinner("Executing task..."):
            try:
                # Run async function
                result = asyncio.run(assistant.execute_task(task_input))
                
                # Store in history
                st.session_state.execution_history.append(result)
                st.session_state.execution_result = result
                
                # Update status
                if result["status"] == "success":
                    status_placeholder.success("✅ Task completed successfully!")
                else:
                    status_placeholder.error(f"❌ Task failed: {result.get('error', 'Unknown error')}")
                    
            except Exception as e:
                st.error(f"Execution error: {str(e)}")
                import traceback
                st.code(traceback.format_exc())
            finally:
                st.session_state.is_running = False
    
    # Display results if available
    if st.session_state.execution_result and st.session_state.execution_result["status"] == "success":
        result = st.session_state.execution_result
        
        with tab2:
            st.header("Results Summary")
            
            # Display verification status
            verification = result['output'].get('verification', {})
            col1, col2, col3 = st.columns(3)
            
            with col1:
                status_color = {
                    "complete": "🟢",
                    "partial": "🟡",
                    "incomplete": "🔴"
                }.get(verification.get('status', 'partial'), '⚪')
                st.metric("Verification Status", f"{status_color} {verification.get('status', 'Unknown').title()}")
            
            with col2:
                st.metric("Steps Completed", f"{verification.get('steps_completed', 0)}/{verification.get('steps_total', 0)}")
            
            with col3:
                if 'timestamp' in result:
                    st.metric("Execution Time", datetime.fromisoformat(result['timestamp']).strftime("%H:%M:%S"))
            
            # Display data
            data = result['output'].get('data', {})
            
            if 'weather' in data:
                st.subheader("🌤️ Weather Information")
                weather_col1, weather_col2 = st.columns(2)
                
                with weather_col1:
                    st.markdown(format_weather_data(data['weather']))
                
                with weather_col2:
                    # Create weather visualization
                    weather_metrics = []
                    weather_obj = data['weather']
                    
                    # Handle both nested (current) and flat structures
                    current = weather_obj.get('current', weather_obj)
                    
                    temp = weather_obj.get('temperature') or current.get('temp_c')
                    if temp is not None and temp != 'N/A':
                        weather_metrics.append({'Metric': 'Temperature (°C)', 'Value': float(temp) if isinstance(temp, (int, float)) else 0})
                    
                    feels = weather_obj.get('feels_like') or current.get('feelslike_c')
                    if feels is not None and feels != 'N/A':
                        weather_metrics.append({'Metric': 'Feels Like (°C)', 'Value': float(feels) if isinstance(feels, (int, float)) else 0})
                    
                    humidity = weather_obj.get('humidity') or current.get('humidity')
                    if humidity is not None and humidity != 'N/A':
                        weather_metrics.append({'Metric': 'Humidity (%)', 'Value': float(humidity) if isinstance(humidity, (int, float)) else 0})
                    
                    wind = weather_obj.get('wind_speed') or current.get('wind_kph')
                    if wind is not None and wind != 'N/A':
                        weather_metrics.append({'Metric': 'Wind Speed (km/h)', 'Value': float(wind) if isinstance(wind, (int, float)) else 0})
                    
                    if weather_metrics:
                        weather_df = pd.DataFrame(weather_metrics)
                        fig = px.bar(weather_df, x='Metric', y='Value', title="Weather Metrics")
                        st.plotly_chart(fig, use_container_width=True)
            
            # Check for repository data
            repo_keys = [key for key in data.keys() if any(term in key.lower() for term in ['repo', 'github', 'repository'])]
            has_repo_data = False
            
            for key in repo_keys:
                repo_data = data[key]
                if repo_data:  # Check if not empty
                    has_repo_data = True
                    break
            
            if has_repo_data:
                st.subheader("💻 Repository Information")
                
                # Try to find repository data
                repos_df = pd.DataFrame()
                
                for key in repo_keys:
                    repo_data = data[key]
                    if repo_data:
                        df = create_repositories_dataframe(repo_data)
                        if not df.empty:
                            repos_df = pd.concat([repos_df, df], ignore_index=True)
                
                if not repos_df.empty:
                    # Display table
                    st.dataframe(
                        repos_df[['name', 'description', 'stars', 'forks', 'language']],
                        use_container_width=True,
                        column_config={
                            "name": "Repository",
                            "description": "Description",
                            "stars": "Stars",
                            "forks": "Forks",
                            "language": "Language"
                        }
                    )
                    
                    # Create visualization
                    if 'stars' in repos_df.columns and not repos_df.empty:
                        # Get top 10 by stars
                        top_repos = repos_df.nlargest(10, 'stars')
                        fig = px.bar(
                            top_repos,
                            x='name',
                            y='stars',
                            title="Top Repositories by Stars",
                            labels={'name': 'Repository', 'stars': 'Number of Stars'},
                            color='language'
                        )
                        fig.update_layout(xaxis_tickangle=-45)
                        st.plotly_chart(fig, use_container_width=True)
                else:
                    # Fallback to formatted text
                    for key in repo_keys:
                        repo_data = data[key]
                        if repo_data:
                            st.markdown(format_repository_data(repo_data))
            
            # Display raw JSON
            with st.expander("📄 View Raw JSON"):
                st.json(result)
        
        with tab3:
            st.header("Execution Plan")
            
            if 'plan' in result:
                plan = result['plan']
                
                st.subheader(f"Task: {plan.get('task', 'Unknown')}")
                
                # Display steps
                st.subheader("Steps Executed:")
                for i, step in enumerate(plan.get('steps', [])):
                    step_result = next((r for r in result['results'] if r['step_id'] == step['id']), {})
                    
                    status_emoji = {
                        "completed": "✅",
                        "failed": "❌",
                        "running": "⏳",
                        "pending": "⏸️"
                    }.get(step_result.get('status', 'pending'), '❓')
                    
                    with st.expander(f"{status_emoji} Step {step['id']}: {step['description']}"):
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.write("**Tool:**", step['tool'])
                            st.write("**Parameters:**")
                            for param, value in step.get('parameters', {}).items():
                                st.write(f"- `{param}`: `{value}`")
                        
                        with col2:
                            if step_result.get('result'):
                                st.write("**Result:**")
                                st.json(step_result['result'], expanded=False)
                            if step_result.get('error'):
                                st.error(f"Error: {step_result['error']}")
        
        with tab4:
            st.header("Tool Usage Statistics")
            
            if 'results' in result:
                # Calculate tool usage
                tool_usage = {}
                for step_result in result['results']:
                    step_id = step_result['step_id']
                    step_plan = next((s for s in result['plan']['steps'] if s['id'] == step_id), {})
                    tool_name = step_plan.get('tool', 'unknown')
                    
                    if tool_name not in tool_usage:
                        tool_usage[tool_name] = {'success': 0, 'failed': 0}
                    
                    if step_result['status'] == 'completed':
                        tool_usage[tool_name]['success'] += 1
                    else:
                        tool_usage[tool_name]['failed'] += 1
                
                # Display tool usage
                if tool_usage:
                    tool_data = []
                    for tool, stats in tool_usage.items():
                        tool_data.append({
                            'Tool': tool,
                            'Successful': stats['success'],
                            'Failed': stats['failed'],
                            'Total': stats['success'] + stats['failed']
                        })
                    
                    if tool_data:
                        tool_df = pd.DataFrame(tool_data)
                        st.dataframe(tool_df, use_container_width=True)
                        
                        # Create pie chart
                        if not tool_df.empty and 'Total' in tool_df.columns:
                            fig = px.pie(
                                tool_df,
                                values='Total',
                                names='Tool',
                                title="Tool Usage Distribution"
                            )
                            st.plotly_chart(fig, use_container_width=True)
                
                # Display API response times (simulated)
                st.subheader("Performance Metrics")
                metrics_cols = st.columns(3)
                
                with metrics_cols[0]:
                    total_calls = len(result['results'])
                    st.metric("Total API Calls", total_calls)
                with metrics_cols[1]:
                    successful_calls = len([r for r in result['results'] if r['status'] == 'completed'])
                    st.metric("Successful Calls", successful_calls)
                with metrics_cols[2]:
                    success_rate = (successful_calls / total_calls * 100) if total_calls > 0 else 0
                    st.metric("Success Rate", f"{success_rate:.1f}%")

elif execute_btn and not task_input:
    st.warning("⚠️ Please enter a task to execute!")
