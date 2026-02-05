# AI Operations Assistant 🤖

A multi-agent AI system that executes natural language tasks using AI planning, real API integrations (GitHub and Weather), and structured reasoning.

## ✨ Features

- **Multi-agent Architecture**: Planner, Executor, and Verifier agents
- **Real API Integrations**: GitHub repositories & Weather data
- **No API Keys Required**: Pre-configured weather API
- **Multiple Interfaces**: Web UI, CLI, and REST API
- **Local Execution**: Runs entirely on your machine
- **Error Handling**: Automatic fallbacks and retries

## 🚀 Quick Start (5 Minutes)

### Step 1: Clone & Navigate
```bash
git clone https://github.com/yourusername/ai_ops_assistant.git
cd ai_ops_assistant
```

### Step 2: Create Virtual Environment
**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**Mac/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Get Gemini API Key (FREE)
1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Sign in with Google account
3. Click "Create API Key"
4. Copy your key

### Step 5: Create `.env` File
Create a file named `.env` in the project root:

```env
# Required: Paste your Gemini key here
GEMINI_API_KEY=your_gemini_key_here

# Optional: Add GitHub token for higher limits
GITHUB_TOKEN=your_github_token_here

# Weather API already configured!
WEATHER_API_KEY=RKQAAWTEQR3CNVDEP5QWB4BQD
```

### Step 6: Run the Application
**Web Interface (Recommended):**
```bash
python app.py
```
Open browser: http://localhost:8501

**Command Line:**
```bash
python main.py --task "Get weather in London"
```

## 🎯 5 Example Tasks to Try

Copy and paste these into the web interface:

1. **Basic Weather**  
   `Get weather in Tokyo`

2. **Repository Search**  
   `Find trending Python repositories with most stars`

3. **Combined Task**  
   `Get weather in Paris and show me JavaScript projects`

4. **Compare Cities**  
   `Compare weather between New York and London`

5. **Tech Stack**  
   `Find machine learning repositories and weather in San Francisco`

## 📁 Project Structure

```
ai_ops_assistant/
├── app.py                    # Main web interface (Streamlit)
├── main.py                   # CLI interface
├── agents/                   # Multi-agent system
│   ├── planner.py           # Breaks tasks into steps
│   ├── executor.py          # Executes API calls
│   └── verifier.py          # Validates results
├── tools/                   # API integrations
│   ├── weather_tool.py      # Visual Crossing Weather API
│   ├── github_tool.py       # GitHub API
│   └── tool_registry.py     # Tool management
├── llm/                     # AI integration
│   └── llm_client.py        # Gemini API client
├── config/                  # Configuration
│   └── settings.py          # Environment settings
├── requirements.txt         # Python dependencies
└── .env                    # Your API keys (create this)
```

## 🔧 How It Works

### 1. **Planning Phase**
- Gemini AI analyzes your natural language task
- Creates step-by-step execution plan
- Example: "Get weather in London" → Step 1: Call weather API for London

### 2. **Execution Phase**
- Executes each step using appropriate APIs
- Weather API: Visual Crossing
- GitHub API: Search repositories

### 3. **Verification Phase**
- Validates API responses
- Formats clean output
- Returns structured data

## 💻 Usage Options

### Web Interface (Easiest)
```bash
python app.py
```
- User-friendly interface
- Real-time progress
- Visual results display

### Command Line Interface
```bash
# Single task
python main.py --task "Get weather in London"

# Interactive mode
python main.py

# Run example file
python main.py --file examples/tasks.txt
```

### REST API Server
```bash
python main.py --api
```
```bash
# Test API
curl http://localhost:8000/health

# Execute task via API
curl -X POST http://localhost:8000/execute \
  -H "Content-Type: application/json" \
  -d '{"task": "Get weather in London"}'
```

## 🛠️ Available Tools

### Weather Tool
- **Description**: Get current weather for any city
- **Parameters**: `city` (required)
- **API**: Visual Crossing (pre-configured)
- **Example**: `{"city": "London"}`

### GitHub Tool
- **Description**: Search GitHub repositories
- **Parameters**: `query`, `language`, `sort`, `per_page`
- **API**: GitHub REST API
- **Example**: `{"query": "python", "per_page": 5}`

## 🆓 Free Tier Limits

| Service | Free Limit | What You Get |
|---------|------------|--------------|
| **Gemini AI** | 60 requests/minute | AI planning & reasoning |
| **Weather API** | 1,000 records/day | Current weather & forecast |
| **GitHub API** | 60 requests/hour | Repository search without token |

## 🔍 Troubleshooting

### Common Issues & Solutions:

**1. "Gemini API key not configured"**
```bash
# Check your .env file
cat .env
# Should show: GEMINI_API_KEY=your_key_here
```

**2. "Module not found"**
```bash
# Reinstall dependencies
pip install -r requirements.txt --upgrade
```

**3. Port 8501 already in use**
```bash
# Kill existing process
# Windows:
netstat -ano | findstr :8501
taskkill /PID <PID> /F

# Mac/Linux:
lsof -ti:8501 | xargs kill -9
```

**4. Test Individual Components**
```bash
# Test Gemini API
python -c "
import google.generativeai as genai
import os
from dotenv import load_dotenv
load_dotenv()
key = os.getenv('GEMINI_API_KEY')
if key:
    genai.configure(api_key=key)
    model = genai.GenerativeModel('gemini-pro')
    response = model.generate_content('Hello')
    print('✅ Gemini working:', response.text[:50])
else:
    print('❌ No Gemini key in .env')
"

# Test Weather API
python -c "
import asyncio
import httpx
async def test():
    async with httpx.AsyncClient() as client:
        url = 'https://weather.visualcrossing.com/VisualCrossingWebServices/rest/services/timeline/London'
        params = {'key': 'RKQAAWTEQR3CNVDEP5QWB4BQD', 'unitGroup': 'metric'}
        response = await client.get(url, params=params)
        print(f'✅ Weather API: {response.status_code}')
asyncio.run(test())
"
```

## 📝 Creating Your Own Tasks

### Task Format
- Use natural language
- Be specific about cities
- Mention programming languages
- Combine weather and GitHub searches

### Examples:
```
Good: "Get weather in Tokyo and find Python machine learning repositories"
Better: "Get weather in Tokyo and find Python machine learning repos with most stars"
Best: "Get current weather in Tokyo, then search for Python machine learning repositories sorted by stars, show top 5"
```

## 🎮 Advanced Usage

### Parallel Execution
Modify `agents/executor.py` to run steps in parallel:
```python
# Change execute_plan method to use asyncio.gather
results = await asyncio.gather(*[self.execute_step(step) for step in plan.steps])
```

### Add New Tools
1. Create new tool in `tools/` directory
2. Inherit from `BaseTool`
3. Register in `tool_registry.py`
4. Update `ToolType` enum in `schemas/models.py`

### Custom API Endpoints
Extend `api/server.py` to add new endpoints:
```python
@app.post("/custom")
async def custom_endpoint(request: YourModel):
    # Your logic here
    return {"result": "success"}
```

## 🤝 Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature-name`
3. Commit changes: `git commit -m 'Add feature'`
4. Push to branch: `git push origin feature-name`
5. Open Pull Request

### Development Setup
```bash
# Install development dependencies
pip install -r requirements-dev.txt

# Run tests
pytest tests/

# Code formatting
black .
```

```bash
# Final checklist:
# [ ] Cloned repository ✓
# [ ] Created virtual environment ✓
# [ ] Installed requirements ✓
# [ ] Got Gemini API key ✓
# [ ] Created .env file ✓
# [ ] Run: python app.py ✓

# Start using:
python app.py
```

**Enter tasks like:**  
`Get weather in London and find trending Python repositories`  
`Compare weather in New York vs Tokyo`  
`Find AI projects and check weather in San Francisco`

---

*Built with ❤️ using Python, Gemini AI, Streamlit, and real-world APIs*

```Run
python main.py --ui
```