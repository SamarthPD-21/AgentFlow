#!/usr/bin/env python3
"""
AgentFlow — AI-Powered Browser Control System
══════════════════════════════════════════════

Entry point for the AgentFlow automation agent.

This script initializes the system, displays configuration,
and runs the AI-powered browser automation loop.

Usage:
    python main.py                  # Run with default task
    python main.py --task "..."     # Run with custom task
    python main.py --headless       # Run in headless mode

Author: AgentFlow
Version: 1.0.0
"""

import sys
import argparse
import signal

from agentflow.config import load_config, validate_config, DEFAULT_TASK
from agentflow.tools import BrowserTools
from agentflow.agent import AutomationAgent
from agentflow.ui import AgentFlowUI


def parse_arguments() -> argparse.Namespace:
    """Parse command-line arguments.

    Returns:
        Namespace with parsed arguments
    """
    parser = argparse.ArgumentParser(
        description="AgentFlow — AI-Powered Browser Control System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python main.py                           # Default task\n"
            "  python main.py --url google.com -t '...' # Navigate and execute\n"
            "  python main.py --interactive             # Run setup prompt\n"
            "  python main.py --headless                # No browser window\n"
            "  python main.py --max-steps 15            # Limit AI steps\n"
            "  python main.py -p huggingface -m google/gemma-2-27b-it\n"
        ),
    )
    parser.add_argument(
        "--task", "-t",
        type=str,
        default=None,
        help="Custom automation task description",
    )
    parser.add_argument(
        "--url", "-u",
        type=str,
        default=None,
        help="Website URL to start the automation on",
    )
    parser.add_argument(
        "--interactive", "-i",
        action="store_true",
        help="Prompt interactively for URL and task",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run browser in headless mode (no visible window)",
    )
    parser.add_argument(
        "--max-steps",
        type=int,
        default=None,
        help="Maximum number of agent reasoning steps",
    )
    parser.add_argument(
        "--provider", "-p",
        type=str,
        choices=["gemini", "huggingface"],
        default=None,
        help="LLM Provider to use (gemini or huggingface)",
    )
    parser.add_argument(
        "--model", "-m",
        type=str,
        default=None,
        help="Model ID to use (Gemini model name or HF model repository ID)",
    )
    return parser.parse_args()


def main():
    """Main entry point — orchestrates the AgentFlow system."""
    # ── Initialize the UI first for beautiful output ──────
    ui = AgentFlowUI()

    # ── Display the banner ────────────────────────────────
    ui.show_banner()

    # ── Parse CLI arguments ───────────────────────────────
    args = parse_arguments()

    # ── Load configuration ────────────────────────────────
    try:
        config = load_config()
    except Exception as e:
        ui.log_error(f"Configuration error: {str(e)}")
        return 1

    # Apply CLI overrides
    if args.headless:
        config.headless = True
    if args.max_steps:
        config.max_steps = args.max_steps
    if args.provider:
        config.llm_provider = args.provider.lower()
    if args.model:
        if config.llm_provider == "huggingface":
            config.hf_model_id = args.model
        else:
            config.gemini_model = args.model

    # Determine custom URL and task inputs
    url = args.url
    task = args.task

    # Prompt user interactively if interactive flag is set, or if run without args
    if args.interactive or (not url and not task and not args.task):
        ui.console.print("\n[bold #6C63FF]🤖  Interactive Task Setup[/bold #6C63FF]")
        choice = ui.console.input("  ❓  Run default Shadcn Form demo? (y/n) [y]: ").strip().lower()
        if choice in ('n', 'no'):
            url = ui.console.input("  🌐  Enter starting website URL (e.g. google.com): ").strip()
            task = ui.console.input("  📝  Enter task description: ").strip()

            while not url:
                url = ui.console.input("  ❌  URL cannot be empty. Enter starting website URL: ").strip()
            while not task:
                task = ui.console.input("  ❌  Task description cannot be empty. Enter task: ").strip()

    # Prepend URL navigation to the task if URL is specified
    if url and task:
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        config.task = f"Navigate to {url} , then perform this task: {task}"
    elif task:
        config.task = task
    elif url:
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        config.task = f"Navigate to {url} and explore the page."
    elif args.task:
        config.task = args.task

    # Validate configuration after applying overrides and prompts
    if not validate_config(config):
        return 1

    # ── Display configuration ─────────────────────────────
    ui.show_config(config)
    ui.show_task(config.task)

    # ── Initialize browser tools ──────────────────────────
    tools = BrowserTools(
        viewport_width=config.viewport_width,
        viewport_height=config.viewport_height,
        headless=config.headless,
    )

    # ── Initialize the AI agent ───────────────────────────
    agent = AutomationAgent(config=config, tools=tools, ui=ui)

    # ── Handle graceful shutdown ──────────────────────────
    def signal_handler(sig, frame):
        """Handle Ctrl+C gracefully."""
        ui.log_warning("\nInterrupted by user — cleaning up...")
        tools.close()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)

    # ── Run the automation ────────────────────────────────
    try:
        success = agent.run(task=config.task)

        # Show the summary report
        ui.show_summary(agent.step_log, success=success)

        return 0 if success else 1

    except KeyboardInterrupt:
        ui.log_warning("\nInterrupted by user")
        tools.close()
        return 1

    except Exception as e:
        ui.log_error(f"Unexpected error: {str(e)}")
        tools.close()
        return 1


if __name__ == "__main__":
    sys.exit(main() or 0)
