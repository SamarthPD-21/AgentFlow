"""
AgentFlow Terminal UI Module
════════════════════════════

Provides a stunning terminal interface using the Rich library.
Features gradient banners, animated spinners, color-coded step
panels, progress tracking, and summary tables.

Design Philosophy:
    Every agent action should feel visually meaningful. The terminal
    output serves as both a log and a live dashboard, giving the user
    confidence in what the AI agent is doing.
"""

import time
from contextlib import contextmanager
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.columns import Columns
from rich.align import Align
from rich.rule import Rule
from rich.live import Live
from rich.spinner import Spinner
from rich.style import Style
from rich import box


# ═══════════════════════════════════════════════════════════
#  Color Palette — Consistent theming across all UI elements
# ═══════════════════════════════════════════════════════════

COLORS = {
    "primary":    "#6C63FF",   # Purple — main brand color
    "secondary":  "#00D9FF",   # Cyan — accents
    "success":    "#00E676",   # Green — successful actions
    "warning":    "#FFD600",   # Yellow — warnings
    "error":      "#FF5252",   # Red — errors
    "info":       "#82B1FF",   # Light blue — informational
    "muted":      "#78909C",   # Gray — secondary text
    "reasoning":  "#CE93D8",   # Light purple — AI reasoning
    "highlight":  "#FF9100",   # Orange — emphasis
}

# Tool-specific icons for visual distinction
TOOL_ICONS = {
    "take_screenshot": "📸",
    "open_browser":    "🌐",
    "navigate_to_url": "🧭",
    "click_on_screen": "🖱️",
    "send_keys":       "⌨️",
    "scroll":          "📜",
    "double_click":    "🖱️🖱️",
    "done":            "✅",
}


class AgentFlowUI:
    """Rich-powered terminal UI for the AgentFlow automation agent.

    Provides methods for displaying banners, logging agent steps,
    showing AI reasoning, and presenting summary reports.

    Usage:
        ui = AgentFlowUI()
        ui.show_banner()
        ui.log_step(1, "navigate_to_url", {"url": "..."}, "Going to the page")
        ui.show_summary(steps)
    """

    def __init__(self):
        """Initialize the terminal UI with a Rich console."""
        self.console = Console()
        self.start_time = time.time()

    # ───────────────────────────────────────────────────────
    #  Banner — Displayed once at startup
    # ───────────────────────────────────────────────────────

    def show_banner(self):
        """Display the AgentFlow ASCII art banner with gradient styling."""
        banner_lines = [
            "  ╔═══════════════════════════════════════════════════════════════╗",
            "  ║                                                               ║",
            "  ║     █████╗  ██████╗ ███████╗███╗   ██╗████████╗               ║",
            "  ║    ██╔══██╗██╔════╝ ██╔════╝████╗  ██║╚══██╔══╝               ║",
            "  ║    ███████║██║  ███╗█████╗  ██╔██╗ ██║   ██║                  ║",
            "  ║    ██╔══██║██║   ██║██╔══╝  ██║╚██╗██║   ██║                  ║",
            "  ║    ██║  ██║╚██████╔╝███████╗██║ ╚████║   ██║                  ║",
            "  ║    ╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝  ╚═══╝   ╚═╝                  ║",
            "  ║                     F  L  O  W                                ║",
            "  ║                                                               ║",
            "  ║          🤖  AI-Powered Browser Control System  🤖            ║",
            "  ║                                                               ║",
            "  ╚═══════════════════════════════════════════════════════════════╝",
        ]

        # Apply gradient: purple → cyan across lines
        gradient_colors = [
            "#6C63FF", "#6C63FF", "#7B6EFF", "#8A79FF",
            "#5B8CFF", "#3DA5FF", "#1FBFFF", "#00D9FF",
            "#00D9FF", "#00E5FF", "#00D9FF", "#00D9FF", "#6C63FF",
        ]

        styled_banner = Text()
        for i, line in enumerate(banner_lines):
            color = gradient_colors[i] if i < len(gradient_colors) else COLORS["primary"]
            styled_banner.append(line + "\n", style=Style(color=color, bold=True))

        self.console.print()
        self.console.print(Align.center(styled_banner))
        self.console.print()

    # ───────────────────────────────────────────────────────
    #  Configuration Panel
    # ───────────────────────────────────────────────────────

    def show_config(self, config):
        """Display the current configuration in a styled panel.

        Args:
            config: AgentConfig object with current settings
        """
        table = Table(
            show_header=False,
            box=None,
            padding=(0, 2),
            expand=True,
        )
        table.add_column("Key", style=f"bold {COLORS['info']}")
        table.add_column("Value", style=f"{COLORS['secondary']}")

        table.add_row("🤖  Provider", config.llm_provider.upper())

        if config.llm_provider == "huggingface":
            # Mask Hugging Face token for security
            hf_token = config.hf_token
            masked_token = hf_token[:8] + "•" * 20 + hf_token[-4:] if len(hf_token) > 12 else "••••••••"
            table.add_row("🔑  HF Token", masked_token)
            table.add_row("🧠  Model ID", config.hf_model_id)
        else:
            # Mask Gemini API key for security
            gemini_key = config.gemini_api_key
            masked_key = gemini_key[:8] + "•" * 20 + gemini_key[-4:] if len(gemini_key) > 12 else "••••••••"
            table.add_row("🔑  API Key", masked_key)
            table.add_row("🧠  Model", config.gemini_model)

        table.add_row("🖥️  Viewport", f"{config.viewport_width} × {config.viewport_height}")
        table.add_row("👻  Headless", "Yes" if config.headless else "No")
        table.add_row("🔄  Max Steps", str(config.max_steps))
        table.add_row("📂  Active Run Dir", str(config.run_dir))

        panel = Panel(
            table,
            title="[bold]⚙️  Configuration[/bold]",
            border_style=COLORS["muted"],
            box=box.ROUNDED,
            padding=(1, 2),
        )
        self.console.print(panel)


    # ───────────────────────────────────────────────────────
    #  Task Display
    # ───────────────────────────────────────────────────────

    def show_task(self, task: str):
        """Display the automation task in a highlighted panel.

        Args:
            task: The task description string
        """
        panel = Panel(
            Text(task, style=f"italic {COLORS['highlight']}"),
            title="[bold]🎯  Target Task[/bold]",
            border_style=COLORS["highlight"],
            box=box.DOUBLE,
            padding=(1, 2),
        )
        self.console.print(panel)
        self.console.print()

    # ───────────────────────────────────────────────────────
    #  Step Logging — The core agent action display
    # ───────────────────────────────────────────────────────

    def log_step(self, step_num: int, tool: str, args: dict, reasoning: str):
        """Display a richly formatted agent step with tool, args, and reasoning.

        Args:
            step_num:  Current step number
            tool:      Tool name being executed
            args:      Tool arguments dictionary
            reasoning: AI's reasoning for this action
        """
        icon = TOOL_ICONS.get(tool, "🔧")

        # Build the step content
        content = Text()

        # Reasoning line
        content.append("💭 Reasoning: ", style=f"bold {COLORS['reasoning']}")
        content.append(f"{reasoning}\n\n", style=COLORS["reasoning"])

        # Tool line
        content.append("🔧 Tool: ", style=f"bold {COLORS['info']}")
        content.append(f"{tool}\n", style=f"bold {COLORS['secondary']}")

        # Args lines
        if args:
            content.append("📎 Args: ", style=f"bold {COLORS['muted']}")
            args_str = ", ".join(f"{k}={repr(v)}" for k, v in args.items())
            content.append(f"{args_str}\n", style=COLORS["muted"])

        panel = Panel(
            content,
            title=f"[bold]{icon}  Step {step_num}[/bold]",
            border_style=COLORS["primary"],
            box=box.ROUNDED,
            padding=(0, 2),
        )
        self.console.print(panel)

    # ───────────────────────────────────────────────────────
    #  Result Logging
    # ───────────────────────────────────────────────────────

    def log_result(self, success: bool, message: str):
        """Display the result of a tool execution.

        Args:
            success: Whether the tool executed successfully
            message: Result description
        """
        if success:
            style = COLORS["success"]
            icon = "✅"
        else:
            style = COLORS["error"]
            icon = "❌"

        self.console.print(f"  {icon}  ", style=f"bold {style}", end="")
        self.console.print(message, style=style)
        self.console.print()

    # ───────────────────────────────────────────────────────
    #  AI Thinking Spinner
    # ───────────────────────────────────────────────────────

    @contextmanager
    def thinking(self, message: str = "AI is analyzing the screenshot..."):
        """Context manager that shows an animated spinner during AI processing.

        Args:
            message: Text to display alongside the spinner

        Usage:
            with ui.thinking("Analyzing page layout..."):
                result = gemini.generate(...)
        """
        spinner_text = Text()
        spinner_text.append("  🧠 ", style="bold")
        spinner_text.append(message, style=f"italic {COLORS['reasoning']}")

        with self.console.status(
            spinner_text,
            spinner="dots12",
            spinner_style=COLORS["primary"],
        ):
            yield

    # ───────────────────────────────────────────────────────
    #  Info / Warning / Error Messages
    # ───────────────────────────────────────────────────────

    def log_info(self, message: str):
        """Display an informational message."""
        self.console.print(f"  💡  {message}", style=COLORS["info"])

    def log_warning(self, message: str):
        """Display a warning message."""
        self.console.print(f"  ⚠️   {message}", style=f"bold {COLORS['warning']}")

    def log_error(self, message: str):
        """Display an error message in a red panel."""
        panel = Panel(
            Text(message, style=f"bold {COLORS['error']}"),
            title="[bold red]❌  Error[/bold red]",
            border_style=COLORS["error"],
            box=box.HEAVY,
            padding=(0, 2),
        )
        self.console.print(panel)

    def log_screenshot(self, path: str):
        """Display a screenshot save notification."""
        self.console.print(
            f"  📸  Screenshot saved → [bold underline]{path}[/bold underline]",
            style=COLORS["muted"],
        )

    # ───────────────────────────────────────────────────────
    #  Section Dividers
    # ───────────────────────────────────────────────────────

    def divider(self, title: str = ""):
        """Print a styled horizontal divider."""
        self.console.print()
        self.console.print(
            Rule(title=title, style=COLORS["muted"], characters="─")
        )
        self.console.print()

    # ───────────────────────────────────────────────────────
    #  Summary Report — Displayed at the end of a run
    # ───────────────────────────────────────────────────────

    def show_summary(self, steps: list, success: bool = True):
        """Display a comprehensive summary table of all agent actions.

        Args:
            steps:   List of step dictionaries with keys:
                     {step, tool, args, reasoning, success, duration}
            success: Whether the overall task completed successfully
        """
        elapsed = time.time() - self.start_time

        self.divider("📊  Execution Summary")

        # ── Stats row ─────────────────────────────────────
        stats_table = Table(show_header=False, box=None, padding=(0, 3))
        stats_table.add_column("Label", style=f"bold {COLORS['muted']}")
        stats_table.add_column("Value", style=f"bold {COLORS['secondary']}")

        successful_steps = sum(1 for s in steps if s.get("success", False))
        failed_steps = len(steps) - successful_steps

        stats_table.add_row("Total Steps", str(len(steps)))
        stats_table.add_row("Successful", f"[{COLORS['success']}]{successful_steps}[/]")
        stats_table.add_row("Failed", f"[{COLORS['error']}]{failed_steps}[/]")
        stats_table.add_row("Total Time", f"{elapsed:.1f}s")

        self.console.print(Align.center(stats_table))
        self.console.print()

        # ── Detailed steps table ──────────────────────────
        table = Table(
            title="Action Log",
            box=box.SIMPLE_HEAVY,
            title_style=f"bold {COLORS['primary']}",
            header_style=f"bold {COLORS['info']}",
            border_style=COLORS["muted"],
            show_lines=True,
            expand=True,
        )

        table.add_column("#", style="bold", width=4, justify="center")
        table.add_column("Tool", style=f"bold {COLORS['secondary']}", width=18)
        table.add_column("Reasoning", style=COLORS["reasoning"], ratio=2)
        table.add_column("Status", width=8, justify="center")

        for step in steps:
            icon = TOOL_ICONS.get(step["tool"], "🔧")
            status = f"[{COLORS['success']}]✅[/]" if step.get("success") else f"[{COLORS['error']}]❌[/]"

            # Truncate long reasoning for table display
            reasoning = step.get("reasoning", "")
            if len(reasoning) > 80:
                reasoning = reasoning[:77] + "..."

            table.add_row(
                str(step["step"]),
                f"{icon} {step['tool']}",
                reasoning,
                status,
            )

        self.console.print(table)
        self.console.print()

        # ── Final status ──────────────────────────────────
        if success:
            final_panel = Panel(
                Align.center(
                    Text("🎉  Task Completed Successfully!  🎉", style=f"bold {COLORS['success']}")
                ),
                border_style=COLORS["success"],
                box=box.DOUBLE,
                padding=(1, 4),
            )
        else:
            final_panel = Panel(
                Align.center(
                    Text("⚠️  Task ended (max steps reached or error)", style=f"bold {COLORS['warning']}")
                ),
                border_style=COLORS["warning"],
                box=box.DOUBLE,
                padding=(1, 4),
            )

        self.console.print(final_panel)
        self.console.print()
