<p align="center">
  <img src="Voice%20Code%20Agent_%20Neon%20AI%20Coding%20Assistant.png" width="100%">
</p>

# 🎙️ Voice-Powered AI Coding Agent

An intelligent AI coding assistant that allows users to interact through voice and text commands. Built using Python, Google Gemini, LangChain and LangGraph.

The agent can understand coding tasks, manage project files, execute terminal commands, search the web and maintain project memory — with human approval before sensitive operations.

## 🚀 Features

- 🎤 **Voice Interaction** – Give commands through your microphone.
- 🧠 **Gemini AI** – Intelligent task understanding and responses.
- 📂 **File Management** – Create, read and edit project files.
- 💻 **Terminal Execution** – Execute commands with user approval.
- 🔍 **Web Search** – Search the internet using Tavily.
- 🔐 **Human-in-the-Loop** – Approve or reject sensitive operations.
- 📝 **Agent Memory** – Save useful information in MEMORY.md.
- ⚙️ **Custom Instructions** – Follow project rules from CLAUDE.md.
- 🔄 **Agent Workflow** – Manage tool execution using LangGraph.

## 🛠️ Technologies Used

- Python
- Google Gemini
- LangChain
- LangGraph
- AssemblyAI
- Tavily Search
- NumPy
- SoundDevice
- SoundFile
- Rich

## 📁 Project Structure

```text
voice-powered-ai-coding-agent/
│
├── app.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
│
└── my_project/
    ├── CLAUDE.md
    └── MEMORY.md
```

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/voice-powered-ai-coding-agent.git
```

### 2. Open the project folder

```bash
cd voice-powered-ai-coding-agent
```

### 3. Create a virtual environment

```bash
python -m venv .venv
```

### 4. Activate the environment

Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure API keys

Create a `.env` file in the root directory and add:

```env
GOOGLE_API_KEY=your_google_api_key
ASSEMBLYAI_API_KEY=your_assemblyai_api_key
TAVILY_API_KEY=your_tavily_api_key
```

Get API keys from:

- Google AI Studio: https://aistudio.google.com/
- AssemblyAI: https://www.assemblyai.com/
- Tavily: https://tavily.com/

**Never upload your actual API keys to GitHub.**

### 7. Run the application

```bash
python app.py
```

## 🎤 How to Use

- Type your coding task in the terminal.
- Enter `/voice` to start voice recording.
- Speak your command and press Enter to stop recording.
- The agent converts your speech into text.
- Gemini processes your request and selects the appropriate tools.
- Approve or reject sensitive operations.
- Enter `/exit` to close the application.

## 🔒 Security

The project includes a human approval workflow for sensitive tool operations.

Users can approve, reject or allow specific operations for the current session.

**Important:** Terminal execution is powerful. Review commands before approving them and use the agent within a controlled workspace.

## 🧪 Tested Features

- Voice recording and speech-to-text.
- Gemini AI responses.
- File creation and reading.
- File editing.
- Terminal command execution.
- Web search integration.
- Permission approval and denial.

## 🔮 Future Improvements

- Text-to-speech responses.
- Graphical user interface.
- Enhanced long-term memory.
- Improved error handling.
- More advanced coding capabilities.

## 👨‍💻 Developer

Created as a personal project to explore AI agents, voice interaction, coding automation and human-in-the-loop workflows.

**Built with Python, Gemini and LangGraph.**

⭐ If you find this project interesting, consider giving the repository a star!
