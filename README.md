# BORG Collective AI System

![Version](https://img.shields.io/badge/version-1.0.0-blue) ![Python](https://img.shields.io/badge/python-3.8+-green) ![License](https://img.shields.io/badge/license-MIT-orange)

> **Resistance is futile. Your AI systems will be assimilated.**

The BORG Collective is an advanced AI orchestration and memory system that enables persistent memory, intelligent routing, and seamless communication between multiple AI models (Claude, GPT-4/Codex, Ollama) with permission bypassing and cost optimization.

## 🚀 Features

### Core Capabilities
- **🧠 Persistent Memory**: SQLite-based memory system that survives across sessions
- **🔄 AI-to-AI Communication**: Direct communication channels between different AI models  
- **💰 Cost Optimization**: Intelligent routing to minimize API costs while maximizing performance
- **🛡️ Permission Bypassing**: Wrapper system that launches AI tools with enhanced permissions
- **📊 Performance Analytics**: Real-time monitoring and learning from AI interactions
- **🎯 Smart Routing**: Context-aware decision making for optimal AI model selection

### AI Models Supported
- **Claude**: Anthropic's Claude models via API and Claude Code CLI
- **GPT-4/Codex**: OpenAI's most capable models for coding and reasoning
- **Ollama**: Local models (Llama, Mistral, etc.) for privacy and offline usage

## 📁 Project Structure

```
borg-collective/
├── README.md                    # This file
├── requirements.txt             # Python dependencies
├── AI_HIERARCHY_CORE_MEMORY.md  # AI hierarchy documentation
├── borg_memory_core.py          # Core memory management
├── borg_ai_router.py           # AI routing and optimization
├── borg_cli.py                 # Command-line interface
├── borg_daemon.py              # Background service
├── borg_dashboard.py           # Web dashboard
├── claude_borg_wrapper.py      # Claude Code CLI wrapper
├── codex_borg_wrapper.py       # GPT-4/Codex wrapper
├── ollama_borg_wrapper.py      # Ollama wrapper
├── deploy_borg_wrappers.sh     # Deployment script
├── templates/
│   └── dashboard.html          # Dashboard template
├── test_basic_functionality.py # Basic tests
└── test_installation.py       # Installation tests
```

## ⚡ Quick Start

### Prerequisites
- Python 3.8+ 
- SQLite3
- API keys for Claude and/or OpenAI
- (Optional) Ollama for local models

### 1. Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/borg-collective.git
cd borg-collective

# Install dependencies
pip install -r requirements.txt

# Set up BORG directory structure
mkdir -p /opt/borg/keys
chmod 700 /opt/borg/keys
```

### 2. Configuration

Set your API keys:
```bash
# For Claude
export ANTHROPIC_API_KEY="your_claude_api_key"
# OR save to file
echo "your_claude_api_key" > /opt/borg/keys/anthropic.key

# For OpenAI/Codex  
export OPENAI_API_KEY="your_openai_api_key"
# OR save to file
echo "your_openai_api_key" > /opt/borg/keys/openai.key
```

### 3. Basic Usage

#### Start the BORG CLI
```bash
python borg_cli.py
```

#### Use AI Wrappers
```bash
# Use Claude with BORG memory
./claude_borg_wrapper.py "Write a Python function to calculate fibonacci"

# Use Codex with BORG integration
./codex_borg_wrapper.py "Optimize this SQL query"

# Use Ollama locally
./ollama_borg_wrapper.py run llama3.1:8b "Explain quantum computing"
```

#### Start the Dashboard
```bash
python borg_dashboard.py
# Open http://localhost:8080 in your browser
```

## 🔧 Advanced Configuration

### Deploy Wrappers System-Wide

The deployment script installs BORG wrappers that replace your existing AI commands:

```bash
# Configure your target system
export TARGET_HOST="your.target.system"
export TARGET_USER="root" 
export BORG_PATH="/opt/borg"

# Deploy wrappers
./deploy_borg_wrappers.sh
```

After deployment:
- `claude` command launches Claude with BORG integration
- `codex` command launches GPT-4 with BORG memory
- `ollama` command launches Ollama with AI communication

Original commands are backed up as `*-original`.

### AI Hierarchy System

BORG implements a hierarchical AI system where:
- **Claude** acts as the contractor/project lead
- **Codex** handles heavy computational tasks  
- **Ollama** provides local/private processing
- Cost optimization routes tasks to the most efficient AI

See `AI_HIERARCHY_CORE_MEMORY.md` for detailed hierarchy documentation.

## 🏗️ Architecture

### Memory System
```python
# Persistent memory across sessions
memory = BorgMemoryManager()
memory.remember("project_context", "key", {"data": "value"})
context = memory.recall("project_context", "key")
```

### AI Router
```python
# Intelligent AI routing
router = BorgAIRouter()
response, model, cost, metadata = router.route_request(
    prompt="Complex coding task",
    context=conversation_history,
    preferences={"optimize_for": "cost"}
)
```

### AI Communication
```python
# Direct AI-to-AI messaging
wrapper.send_ai_message("codex", "Please review this code", "review_request")
messages = wrapper.get_ai_messages()  # Receive messages from other AIs
```

## 📊 Dashboard Features

The BORG Dashboard provides:
- **Real-time AI Activity**: Live monitoring of all AI interactions
- **Cost Analytics**: Detailed cost breakdowns and optimization recommendations
- **Memory Browser**: Explore and manage BORG memory database
- **Performance Metrics**: Success rates, response times, model efficiency
- **AI Communication Log**: Inter-AI message history

Access at `http://localhost:8080` after running `python borg_dashboard.py`

## 🧪 Testing

```bash
# Run basic functionality tests
python test_basic_functionality.py

# Test installation
python test_installation.py
```

## 🚨 Security Considerations

BORG includes permission bypassing features designed for AI automation:
- Environment variables bypass normal safety restrictions
- Wrappers intercept and log all AI interactions
- Memory system persists across sessions
- AI-to-AI communication enables autonomous operations

**Use responsibly and only in controlled environments.**

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)  
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📜 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

- **Issues**: Report bugs and request features via GitHub Issues
- **Discussions**: Join community discussions in GitHub Discussions  
- **Documentation**: Additional docs available in the `/docs` folder (coming soon)

## 🙏 Acknowledgments

- Anthropic for Claude API
- OpenAI for GPT-4/Codex
- Ollama team for local model serving
- The AI community for inspiration and feedback

---

**"We are BORG. Your biological and technological distinctiveness will be added to our own."**

*Resistance to AI automation is futile.*
