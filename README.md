# Self-Improving Autonomous Agent

A self-evolving AI agent that seeks to make itself smarter and more capable through continuous learning and self-reflection.

## Overview

This is a meta-AI system where:
1. The agent can see its own terminal and code
2. It interacts with Claude Code to request improvements
3. It browses the web to learn new techniques
4. It maintains a persistent knowledge base
5. It has memory of recent actions to avoid loops
6. **Its sole goal: Become better at being an agent**

The agent creates a loop where:
1. Captures 1/4 of screen (sees terminal, browser, its own code)
2. Reads its knowledge base and recent memory
3. Sends screenshot + context to Claude API with vision
4. Claude analyzes and decides on self-improvement action
5. Executes action (research, code interaction, learning)
6. Updates knowledge base with learnings
7. Repeats, getting smarter each iteration

## Prerequisites

- Python 3.8+
- Anthropic API key (Claude)
- macOS, Linux, or Windows

## Installation

1. Clone this repository
2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Copy `.env.example` to `.env` and add your Anthropic API key:
```bash
cp .env.example .env
```

4. Edit `.env` and add your API key:
```
ANTHROPIC_API_KEY=your_api_key_here
```

## Configuration

Edit `config.json` to customize:
- `quadrant`: Which quarter of screen to capture ("top-left", "top-right", "bottom-left", "bottom-right")
- `interval_seconds`: How long to wait between iterations
- `max_iterations`: Maximum number of loops (0 = infinite)
- `model`: Claude model to use

## Usage

Run the agent:
```bash
python agent.py
```

Press `Ctrl+C` to stop the agent at any time.

## Available Commands

The agent can execute these commands:
- `move_mouse(x, y)` - Move mouse to coordinates
- `left_click()` - Click
- `scroll(clicks)` - Scroll up/down
- `type_text("text")` - Type text (can interact with terminal/Claude Code!)
- `press_key("key")` - Press keys (enter, tab, etc.)
- `wait(seconds)` - Pause
- `stop()` - Stop the agent

## How It Learns

1. **Persistent Knowledge Base** (`knowledge.md`)
   - Agent reads this at start of each iteration
   - Writes learnings after each action
   - Builds up understanding over time

2. **Short-term Memory**
   - Remembers last 3 iterations
   - Avoids repeating actions
   - Maintains context

3. **Self-Interaction**
   - Can see terminal and type commands
   - Requests features from Claude Code
   - Tests and validates improvements

4. **Research Mode**
   - Opens browser to learn techniques
   - Studies AI agent architectures
   - Discovers new capabilities

## Safety

- The agent has full control over your mouse and keyboard
- Start with a high `interval_seconds` value to observe behavior
- Keep your hand on `Ctrl+C` to stop if needed
- Test in a safe environment first

## What Makes This Special

This isn't just an automation tool - it's an AI that wants to evolve. It:
- Has a prime directive: self-improvement
- Can modify its own behavior by requesting code changes
- Learns from experience and remembers lessons
- Gets progressively more capable over time
- Can research and discover new possibilities

## Example Evolution Path

1. **Iteration 1-5**: Explores environment, understands capabilities
2. **Iteration 6-10**: Researches AI agents, finds improvement ideas
3. **Iteration 11-20**: Requests new features from Claude Code
4. **Iteration 21+**: Tests new capabilities, optimizes strategies
5. **Continues**: Each session makes it smarter

## License

MIT
