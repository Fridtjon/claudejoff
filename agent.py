#!/usr/bin/env python3
"""
Autonomous Screen Agent
Captures screen, sends to Claude, executes commands based on AI decisions
"""

import os
import sys
import json
import time
import base64
import re
from datetime import datetime
from io import BytesIO
from typing import Optional, Tuple, Dict, Any

import pyautogui
from PIL import Image, ImageGrab
from anthropic import Anthropic
from dotenv import load_dotenv


class ScreenAgent:
    def __init__(self, config_path: str = "config.json"):
        """Initialize the autonomous screen agent"""
        load_dotenv()

        # Load configuration
        with open(config_path, 'r') as f:
            self.config = json.load(f)

        # Initialize Anthropic client
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY not found in environment variables")

        self.client = Anthropic(api_key=api_key)

        # Safety settings
        pyautogui.FAILSAFE = True  # Move mouse to corner to abort
        pyautogui.PAUSE = 0.5  # Pause between actions

        # State
        self.iteration = 0
        self.running = True
        self.screen_region = None
        self.memory = []  # Store recent iterations for context
        self.max_memory = 3  # Keep last 3 iterations in memory

        print("🤖 Autonomous Screen Agent initialized")
        print(f"📺 Capturing: {self.config['quadrant']} quadrant")
        print(f"⏱️  Interval: {self.config['interval_seconds']}s")
        print(f"🛑 Press Ctrl+C to stop\n")

    def log_findings(self, findings: str, command: str):
        """Log learnings to knowledge base"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"\n### Iteration {self.iteration} - {timestamp}\n"
        log_entry += f"**Thinking:** {findings}\n"
        log_entry += f"**Action:** {command}\n"

        with open("knowledge.md", "a") as f:
            f.write(log_entry)

    def read_knowledge(self) -> str:
        """Read accumulated knowledge from file"""
        try:
            with open("knowledge.md", "r") as f:
                return f.read()
        except FileNotFoundError:
            return "No prior knowledge found. Starting fresh."

    def get_memory_context(self) -> str:
        """Format recent memory for context"""
        if not self.memory:
            return "No recent memory."

        context = "RECENT MEMORY (last few iterations):\n"
        for mem in self.memory[-self.max_memory:]:
            context += f"- Iteration {mem['iteration']}: {mem['action']} -> {mem['result'][:100]}\n"
        return context

    def get_screen_region(self) -> Tuple[int, int, int, int]:
        """Calculate the screen region to capture based on quadrant"""
        if self.screen_region:
            return self.screen_region

        screen_width, screen_height = pyautogui.size()
        half_width = screen_width // 2
        half_height = screen_height // 2

        quadrants = {
            "top-left": (0, 0, half_width, half_height),
            "top-right": (half_width, 0, screen_width, half_height),
            "bottom-left": (0, half_height, half_width, screen_height),
            "bottom-right": (half_width, half_height, screen_width, screen_height)
        }

        quadrant = self.config.get("quadrant", "top-left")
        self.screen_region = quadrants.get(quadrant, quadrants["top-left"])
        return self.screen_region

    def capture_screen(self) -> Image.Image:
        """Capture the configured quadrant of the screen"""
        region = self.get_screen_region()
        screenshot = ImageGrab.grab(bbox=region)
        return screenshot

    def image_to_base64(self, image: Image.Image) -> str:
        """Convert PIL Image to base64 string"""
        buffered = BytesIO()
        image.save(buffered, format="PNG")
        return base64.b64encode(buffered.getvalue()).decode('utf-8')

    def ask_claude(self, screenshot: Image.Image) -> str:
        """Send screenshot to Claude and get command response"""
        image_data = self.image_to_base64(screenshot)

        # Build context from knowledge and memory
        knowledge = self.read_knowledge()
        memory_context = self.get_memory_context()

        prompt = f"""ITERATION {self.iteration}

{memory_context}

KNOWLEDGE BASE (first 1000 chars):
{knowledge[:1000]}

What do you see in the screenshot? What should you do next to improve yourself?"""

        try:
            message = self.client.messages.create(
                model=self.config.get("model", "claude-opus-4-5-20251101"),
                max_tokens=1024,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": "image/png",
                                    "data": image_data
                                }
                            },
                            {
                                "type": "text",
                                "text": prompt
                            }
                        ]
                    }
                ],
                system=self.config.get("system_prompt", "")
            )

            return message.content[0].text

        except Exception as e:
            print(f"❌ Error calling Claude API: {e}")
            return "COMMAND: wait(5)\nREASON: Error occurred, waiting before retry"

    def parse_command(self, response: str) -> Optional[Dict[str, Any]]:
        """Parse Claude's response to extract command"""
        # Look for COMMAND: line
        command_match = re.search(r'COMMAND:\s*(\w+)\((.*?)\)', response, re.IGNORECASE)
        reason_match = re.search(r'(?:REASON|FINDINGS):\s*(.+?)(?:\n|$)', response, re.IGNORECASE)

        if not command_match:
            print("⚠️  No valid command found in response")
            return None

        command_name = command_match.group(1)
        args_str = command_match.group(2).strip()
        reason = reason_match.group(1).strip() if reason_match else "No reason provided"

        # Parse arguments
        args = []
        if args_str:
            # Handle string arguments in quotes
            if '"' in args_str or "'" in args_str:
                args = [args_str.strip('"').strip("'")]
            else:
                # Handle numeric arguments
                args = [arg.strip() for arg in args_str.split(',')]

        return {
            "command": command_name,
            "args": args,
            "reason": reason
        }

    def execute_command(self, cmd_dict: Dict[str, Any]) -> bool:
        """Execute the parsed command. Returns True to continue, False to stop"""
        command = cmd_dict["command"].lower()
        args = cmd_dict["args"]
        reason = cmd_dict["reason"]

        print(f"🎯 Command: {command}({', '.join(map(str, args))})")
        print(f"💭 Reason: {reason}")

        try:
            if command == "move_mouse":
                if len(args) >= 2:
                    x, y = int(args[0]), int(args[1])
                    # Convert relative coordinates to absolute
                    region = self.get_screen_region()
                    abs_x = region[0] + x
                    abs_y = region[1] + y
                    pyautogui.moveTo(abs_x, abs_y, duration=0.5)
                    print(f"  → Moved mouse to ({abs_x}, {abs_y})")

            elif command == "left_click":
                pyautogui.click()
                print("  → Left clicked")

            elif command == "right_click":
                pyautogui.rightClick()
                print("  → Right clicked")

            elif command == "double_click":
                pyautogui.doubleClick()
                print("  → Double clicked")

            elif command == "type_text":
                if args:
                    text = args[0]
                    pyautogui.write(text, interval=0.1)
                    print(f"  → Typed: {text}")

            elif command == "press_key":
                if args:
                    key = args[0].lower()
                    pyautogui.press(key)
                    print(f"  → Pressed key: {key}")

            elif command == "scroll":
                if args:
                    clicks = int(args[0])
                    pyautogui.scroll(clicks * 100)  # Multiply for more noticeable scrolling
                    direction = "down" if clicks > 0 else "up"
                    print(f"  → Scrolled {direction} ({abs(clicks)} clicks)")

            elif command == "wait":
                if args:
                    seconds = float(args[0])
                    print(f"  → Waiting {seconds}s")
                    time.sleep(seconds)

            elif command == "stop":
                print("  → Stopping agent")
                return False

            else:
                print(f"  ⚠️  Unknown command: {command}")

            return True

        except Exception as e:
            print(f"  ❌ Error executing command: {e}")
            return True  # Continue despite error

    def run(self):
        """Main loop: capture, analyze, act"""
        try:
            while self.running:
                max_iter = self.config.get("max_iterations", 0)
                if max_iter > 0 and self.iteration >= max_iter:
                    print(f"\n✅ Reached max iterations ({max_iter})")
                    break

                self.iteration += 1
                print(f"\n{'='*60}")
                print(f"🔄 Iteration {self.iteration}")
                print(f"{'='*60}")

                # 1. Capture screen
                print("📸 Capturing screen...")
                screenshot = self.capture_screen()

                # 2. Ask Claude
                print("🧠 Asking Claude...")
                response = self.ask_claude(screenshot)
                print(f"\n📝 Claude's response:\n{response}\n")

                # 3. Parse command
                cmd_dict = self.parse_command(response)
                if not cmd_dict:
                    print("⏭️  Skipping to next iteration\n")
                    time.sleep(self.config["interval_seconds"])
                    continue

                # Log findings
                self.log_findings(
                    cmd_dict.get("reason", ""),
                    f"{cmd_dict['command']}({', '.join(map(str, cmd_dict['args']))})"
                )

                # 4. Execute command
                should_continue = self.execute_command(cmd_dict)
                if not should_continue:
                    break

                # 5. Add to memory
                self.memory.append({
                    "iteration": self.iteration,
                    "action": f"{cmd_dict['command']}({', '.join(map(str, cmd_dict['args']))})",
                    "result": cmd_dict.get("reason", "")[:200]
                })
                # Keep only last max_memory iterations
                if len(self.memory) > self.max_memory:
                    self.memory = self.memory[-self.max_memory:]

                # 6. Wait before next iteration
                print(f"\n⏸️  Waiting {self.config['interval_seconds']}s before next iteration...")
                time.sleep(self.config["interval_seconds"])

        except KeyboardInterrupt:
            print("\n\n⚠️  Keyboard interrupt detected")

        except Exception as e:
            print(f"\n\n❌ Fatal error: {e}")
            import traceback
            traceback.print_exc()

        finally:
            print("\n👋 Agent stopped")


def main():
    """Entry point"""
    print("="*60)
    print("  AUTONOMOUS SCREEN AGENT")
    print("="*60)

    try:
        agent = ScreenAgent()
        agent.run()
    except Exception as e:
        print(f"❌ Failed to initialize agent: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
