"""
AgentFlow AI Reasoning Agent
═════════════════════════════

The core intelligence of AgentFlow. Orchestrates the reasoning loop:
extract page elements → AI analysis → tool execution → repeat.
Supports both Google Gemini and Hugging Face models (like Gemma 4 31B IT).
"""

import json
import re
import time
from pathlib import Path
from datetime import datetime

from .config import AgentConfig
from .tools import BrowserTools, ToolResult
from .ui import AgentFlowUI
from .providers import get_provider


# ═══════════════════════════════════════════════════════════
#  System Prompt — Instructs the model on how to be an agent
# ═══════════════════════════════════════════════════════════

SYSTEM_PROMPT = """
You are AgentFlow, an AI-powered browser automation agent. You can analyze
the page structure (interactive elements) and optionally browser screenshots
to decide what actions to take to accomplish a given task.

## Available Tools

You have access to the following tools:

1. **navigate_to_url** — Navigate to a URL
   Args: {{"url": "https://example.com"}}

2. **click_on_screen** — Click at specific pixel coordinates on the page
   Args: {{"x": 450, "y": 320}}

3. **send_keys** — Type text into the currently focused/clicked element
   Args: {{"text": "Hello World"}}

4. **scroll** — Scroll the page
   Args: {{"direction": "down", "amount": 3}}
   Direction can be "up" or "down". Amount is in scroll units (1 unit ≈ 100px).

5. **double_click** — Double-click at coordinates
   Args: {{"x": 450, "y": 320}}

6. **take_screenshot** — Capture the current state (use when you need to see 
   the result of an action)
   Args: {{}}

7. **done** — Signal that the task is complete
   Args: {{"summary": "Brief description of what was accomplished"}}

## Response Format

You MUST respond with ONLY a valid JSON object (no markdown, no explanation 
outside the JSON):

```
{{
    "reasoning": "What I see on the screen/in elements and why I'm taking this action",
    "tool": "tool_name",
    "args": {{}}
}}
```

## Guidelines

1. **Review interactive elements list first** — to interact with any field, button or link, find its exact coordinates (x, y) from the provided list of interactive elements. This is highly efficient and avoids errors.
2. **Click on an input field BEFORE typing** — use click_on_screen to focus the field first, then use send_keys in the next step.
3. **Use scroll** if the form or target elements are not visible in the current viewport.
4. **Be precise with coordinates** — use the exact coordinates (x, y) from the interactive elements list if available.
5. **Take screenshots after important actions** to verify the result.
6. **Signal done** when all form fields have been filled.
7. **Be efficient** — don't take unnecessary actions.

## Important Notes

- The viewport size is {viewport_width}x{viewport_height} pixels.
- Coordinates (0,0) are at the top-left corner of the viewport.
"""


class AutomationAgent:
    """AI-powered browser automation agent supporting multiple providers.

    Orchestrates the reasoning loop: page analysis → AI decision →
    tool execution → repeat. Saves outputs per run.

    Args:
        config: AgentConfig settings
        tools:  BrowserTools instance
        ui:     AgentFlowUI instance
    """

    def __init__(self, config: AgentConfig, tools: BrowserTools, ui: AgentFlowUI):
        self.config = config
        self.tools = tools
        self.ui = ui

        # Initialize the configured AI provider
        self.provider = get_provider(config)

        # Action history for context
        self.history: list[dict] = []
        self.step_log: list[dict] = []

    # ───────────────────────────────────────────────────────
    #  Main Execution Loop
    # ───────────────────────────────────────────────────────

    def run(self, task: str) -> bool:
        """Execute the automation task using the AI reasoning loop.

        Args:
            task: Natural language description of what to automate

        Returns:
            True if the task completed successfully, False otherwise
        """
        self.ui.divider("🚀  Starting Automation")

        # Step 1: Open the browser
        self.ui.log_info("Launching browser...")
        result = self.tools.open_browser()
        self._record_step(0, "open_browser", {}, "Initializing browser", result)

        if not result.success:
            self.ui.log_error(f"Failed to open browser: {result.message}")
            return False

        self.ui.log_result(True, result.message)
        final_success = False
        consecutive_failures = 0

        try:
            # Step 2: Run the reasoning loop
            for step_num in range(1, self.config.max_steps + 1):
                self.ui.divider(f"Step {step_num}/{self.config.max_steps}")

                # Save the HTML source code of the page at this step
                self.tools.save_page_source(step_num, str(self.config.pages_dir))

                # Extract visible interactive elements
                elements = self.tools.get_interactive_elements()
                elements_file = self.config.pages_dir / f"step_{step_num:03d}_elements.json"
                try:
                    with open(elements_file, "w") as ef:
                        json.dump(elements, ef, indent=2)
                except Exception:
                    pass

                # Take a screenshot for run archiving (and for vision models)
                screenshot_result = self.tools.take_screenshot(
                    save_dir=str(self.config.screenshot_dir)
                )

                if not screenshot_result.success:
                    self.ui.log_error(f"Screenshot failed: {screenshot_result.message}")
                    continue

                screenshot_path = screenshot_result.data["path"]
                self.ui.log_screenshot(screenshot_path)

                # Ask provider what to do next
                with self.ui.thinking(f"AI ({self.config.llm_provider}) is analyzing page structure..."):
                    action = self._get_next_action(
                        screenshot_path=screenshot_path,
                        elements=elements,
                        task=task,
                        step_num=step_num,
                    )

                if action is None:
                    self.ui.log_error("Failed to get action from AI")
                    consecutive_failures += 1
                    if consecutive_failures >= 3:
                        self.ui.log_error("Aborting automation: 3 consecutive AI failures encountered.")
                        break
                    continue

                consecutive_failures = 0


                tool_name = action.get("tool", "unknown")
                tool_args = action.get("args", {})
                reasoning = action.get("reasoning", "No reasoning provided")

                # Display the step
                self.ui.log_step(step_num, tool_name, tool_args, reasoning)

                # Check if task is done
                if tool_name == "done":
                    summary = tool_args.get("summary", "Task completed")
                    self._record_step(step_num, "done", tool_args, reasoning,
                                      ToolResult(True, "done", summary))
                    self.ui.log_result(True, f"Agent finished: {summary}")
                    final_success = True
                    return True

                # Execute the tool
                result = self._execute_tool(tool_name, tool_args)
                self._record_step(step_num, tool_name, tool_args, reasoning, result)
                self.ui.log_result(result.success, result.message)

                if not result.success:
                    self.ui.log_warning(
                        f"Tool '{tool_name}' failed — AI will retry with updated context"
                    )

            # Max steps reached
            self.ui.log_warning("Maximum steps reached — stopping agent")
            return False

        finally:
            # Save final execution logs and summary report
            self._save_run_summary(final_success)

            # Rename the run directory based on success/failure status
            new_suffix = "success" if final_success else "failed"
            new_run_dir = self.config.run_dir.parent / self.config.run_dir.name.replace("_running", f"_{new_suffix}")
            try:
                self.config.run_dir.rename(new_run_dir)
                self.config.run_dir = new_run_dir
            except Exception:
                pass

            # Always clean up the browser
            self.ui.log_info("Closing browser...")
            self.tools.close()

    # ───────────────────────────────────────────────────────
    #  AI Reasoning — Call Provider with screenshot + context
    # ───────────────────────────────────────────────────────

    def _get_next_action(self, screenshot_path: str, elements: list[dict],
                          task: str, step_num: int) -> dict | None:
        """Send the current page state to the provider and get the next action.

        Constructs a prompt with the task, action history, and interactive
        elements, then parses the JSON response.

        Args:
            screenshot_path: Path to the current screenshot file
            elements:        List of visible interactive elements
            task:            The automation task description
            step_num:        Current step number

        Returns:
            Dictionary with 'tool', 'args', and 'reasoning' keys,
            or None if the AI call fails
        """
        try:
            # Build the system prompt with viewport dimensions
            system = SYSTEM_PROMPT.format(
                viewport_width=self.config.viewport_width,
                viewport_height=self.config.viewport_height,
            )

            # Format interactive elements list
            elements_text = self._format_elements(elements)

            # Build the user message with context
            history_text = self._format_history()
            user_message = (
                f"## Current Task\n{task}\n\n"
                f"## Step {step_num} of {self.config.max_steps}\n\n"
            )

            if history_text:
                user_message += f"## Previous Actions\n{history_text}\n\n"

            user_message += f"{elements_text}\n\n"

            user_message += (
                "## Current State\n"
                "Analyze the page elements list above to determine where to click "
                "or input text. Decide the next action.\n"
            )

            # Call provider
            response_text = self.provider.generate_action(
                system_prompt=system,
                user_message=user_message,
                screenshot_path=screenshot_path,
            )

            # Parse the JSON response
            return self._parse_action(response_text)

        except Exception as e:
            self.ui.log_error(f"Provider API error: {str(e)}")
            return None

    # ───────────────────────────────────────────────────────
    #  Tool Execution Dispatcher
    # ───────────────────────────────────────────────────────

    def _execute_tool(self, tool_name: str, args: dict) -> ToolResult:
        """Dispatch a tool call to the appropriate BrowserTools method.

        Args:
            tool_name: Name of the tool to execute
            args:      Dictionary of arguments for the tool

        Returns:
            ToolResult from the executed tool
        """
        tool_map = {
            "navigate_to_url": lambda: self.tools.navigate_to_url(args.get("url", "")),
            "click_on_screen": lambda: self.tools.click_on_screen(
                int(args.get("x", 0)), int(args.get("y", 0))
            ),
            "send_keys": lambda: self.tools.send_keys(args.get("text", "")),
            "scroll": lambda: self.tools.scroll(
                args.get("direction", "down"), int(args.get("amount", 3))
            ),
            "double_click": lambda: self.tools.double_click(
                int(args.get("x", 0)), int(args.get("y", 0))
            ),
            "take_screenshot": lambda: self.tools.take_screenshot(
                save_dir=str(self.config.screenshot_dir)
            ),
        }

        executor = tool_map.get(tool_name)
        if executor is None:
            return ToolResult(
                success=False,
                tool=tool_name,
                message=f"Unknown tool: '{tool_name}'",
            )

        return executor()

    # ───────────────────────────────────────────────────────
    #  Response Parsing
    # ───────────────────────────────────────────────────────

    def _parse_action(self, response_text: str) -> dict | None:
        """Parse response text into a structured action dict.

        Handles both raw JSON and JSON wrapped in markdown code blocks.

        Args:
            response_text: Raw text response from model

        Returns:
            Parsed action dictionary or None if parsing fails
        """
        # Try direct JSON parse first
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            pass

        # Try extracting JSON from markdown code blocks
        json_match = re.search(
            r"```(?:json)?\s*\n?(\{.*?\})\s*\n?```",
            response_text,
            re.DOTALL,
        )
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError:
                pass

        # Try finding any JSON object in the text
        brace_match = re.search(r"(\{[^{}]*\})", response_text, re.DOTALL)
        if brace_match:
            try:
                return json.loads(brace_match.group(1))
            except json.JSONDecodeError:
                pass

        # Last resort: try to find nested JSON objects
        nested_match = re.search(r"(\{.*\})", response_text, re.DOTALL)
        if nested_match:
            try:
                return json.loads(nested_match.group(1))
            except json.JSONDecodeError:
                pass

        self.ui.log_error(f"Could not parse AI response: {response_text[:200]}")
        return None

    # ───────────────────────────────────────────────────────
    #  History / Elements Formatting
    # ───────────────────────────────────────────────────────

    def _format_history(self) -> str:
        """Format the action history as a numbered list for the AI prompt.

        Returns:
            Formatted string of previous actions, or empty string
        """
        if not self.history:
            return ""

        lines = []
        for i, entry in enumerate(self.history[-10:], 1):  # Last 10 actions
            status = "✓" if entry["success"] else "✗"
            lines.append(
                f"{i}. [{status}] {entry['tool']}({entry['args_str']}) — {entry['message']}"
            )
        return "\n".join(lines)

    def _format_elements(self, elements: list[dict]) -> str:
        """Format the list of interactive elements as a readable text block.

        Args:
            elements: List of element dictionaries

        Returns:
            Formatted markdown table string
        """
        if not elements:
            return "No visible interactive elements found on the current page viewport."

        lines = ["## Visible Interactive Elements", ""]
        lines.append("| ID | Tag | Type | Text/Label | Placeholder | Coordinates (x, y) | Size |")
        lines.append("|---|---|---|---|---|---|---|")

        for el in elements:
            text = (el.get("text", "") or el.get("aria_label", "")).replace("\n", " ").strip()
            placeholder = el.get("placeholder", "").replace("\n", " ").strip()
            tag = el.get("tag", "")
            el_type = el.get("type", "")
            lines.append(
                f"| {el['id']} | {tag} | {el_type} | {text} | {placeholder} | ({el['x']}, {el['y']}) | {el['width']}x{el['height']} |"
            )
        return "\n".join(lines)

    def _record_step(self, step_num: int, tool: str, args: dict,
                     reasoning: str, result: ToolResult):
        """Record a step in both the history and the step log.

        Args:
            step_num:  Current step number
            tool:      Tool name that was executed
            args:      Tool arguments
            reasoning: AI's reasoning for this action
            result:    ToolResult from execution
        """
        args_str = ", ".join(f"{k}={repr(v)}" for k, v in args.items())

        self.history.append({
            "tool": tool,
            "args_str": args_str,
            "success": result.success,
            "message": result.message,
        })

        self.step_log.append({
            "step": step_num,
            "tool": tool,
            "args": args,
            "reasoning": reasoning,
            "success": result.success,
            "message": result.message,
        })

    def _save_run_summary(self, success: bool):
        """Save final execution log and markdown summary report to the run directory.

        Args:
            success: Whether the overall task completed successfully
        """
        try:
            # 1. Save run_log.json
            log_file = self.config.run_dir / "run_log.json"
            with open(log_file, "w") as lf:
                json.dump(self.step_log, lf, indent=2)

            # 2. Save summary.md
            summary_file = self.config.run_dir / "summary.md"
            elapsed = time.time() - self.ui.start_time
            successful_steps = sum(1 for s in self.step_log if s.get("success", False))
            failed_steps = len(self.step_log) - successful_steps

            history_lines = []
            for entry in self.history:
                status = "✓" if entry["success"] else "✗"
                history_lines.append(f"- [{status}] `{entry['tool']}({entry['args_str']})` — {entry['message']}")

            # Use raw join to bypass backslash restriction in f-strings
            history_block = "\n".join(history_lines) if history_lines else "No actions taken."

            summary_md = f"""# AgentFlow Run Summary

## Execution Details
- **Timestamp**: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
- **Outcome**: {"SUCCESS" if success else "FAILED"}
- **LLM Provider**: {self.config.llm_provider}
- **Model**: {self.config.hf_model_id if self.config.llm_provider == "huggingface" else self.config.gemini_model}
- **Total Steps**: {len(self.step_log)}
- **Successful Steps**: {successful_steps}
- **Failed Steps**: {failed_steps}
- **Duration**: {elapsed:.2f} seconds

## Task
> {self.config.task}

## Action History
{history_block}
"""
            with open(summary_file, "w") as sf:
                sf.write(summary_md)

        except Exception as e:
            self.ui.log_error(f"Failed to save run summary: {str(e)}")
