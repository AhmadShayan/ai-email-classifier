"""
demo.py — Demonstrates the EmailClassifier with 5 sample emails

Run: python demo.py
"""

import sys
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich import box

load_dotenv()

from classifier import EmailClassifier

console = Console()

SAMPLE_EMAILS = [
    {
        "subject": "Interested in automating our onboarding process",
        "body": (
            "Hi there,\n\n"
            "I'm the COO at a SaaS company with about 80 employees. We're spending way too many hours "
            "manually onboarding new customers — data entry, sending welcome emails, setting up accounts. "
            "I came across your agency and I'm curious about your pricing and what an automation project "
            "typically costs. Could we schedule a quick call this week?\n\n"
            "Best, Marcus"
        ),
    },
    {
        "subject": "URGENT: My integration is broken and clients are waiting",
        "body": (
            "I've been a customer for 6 months and the Zapier integration you set up for us completely "
            "stopped working at 3am last night. I have 12 clients whose data isn't syncing and they are "
            "very unhappy. I need this fixed TODAY. I've already tried restarting everything.\n\n"
            "This is unacceptable for the amount we're paying."
        ),
    },
    {
        "subject": "Invoice #INV-2024-089 - Payment Confirmation",
        "body": (
            "Dear Team,\n\n"
            "Please find attached the payment confirmation for Invoice #INV-2024-089 "
            "in the amount of $4,500 USD, processed on March 9, 2026 via wire transfer. "
            "Reference number: TXN-8821934. Please confirm receipt.\n\n"
            "Regards, Accounts Payable\nRetailMax Inc."
        ),
    },
    {
        "subject": "Partnership opportunity — AI tools newsletter (47k subscribers)",
        "body": (
            "Hey,\n\n"
            "I run an AI productivity newsletter with 47,000 subscribers — mostly founders and ops managers. "
            "I think your automation agency would be a great fit for a sponsored feature or an affiliate deal. "
            "I can offer a dedicated email slot or a mention in our weekly roundup. "
            "Open to a rev-share or flat fee. Let me know if you'd like to chat.\n\n"
            "— Priya"
        ),
    },
    {
        "subject": "Make $10,000 working from home!! Limited spots!!!",
        "body": (
            "CONGRATULATIONS! You have been SELECTED to join our exclusive wealth-building program! "
            "No experience needed. Work just 2 hours a day from the comfort of your home. "
            "Click here NOW to claim your FREE starter kit before spots run out. "
            "This offer EXPIRES in 24 HOURS. Don't miss out!!!!! CLICK NOW!!!"
        ),
    },
]

CATEGORY_COLORS = {
    "sales_inquiry": "green",
    "support_request": "yellow",
    "complaint": "red",
    "invoice_payment": "blue",
    "partnership": "magenta",
    "spam": "bright_black",
    "other": "white",
    "error": "red",
}

CATEGORY_ICONS = {
    "sales_inquiry": "💼",
    "support_request": "🔧",
    "complaint": "🚨",
    "invoice_payment": "💰",
    "partnership": "🤝",
    "spam": "🗑️",
    "other": "📧",
    "error": "❌",
}


def confidence_bar(score: float, width: int = 12) -> str:
    """Return an ASCII progress bar for confidence score."""
    filled = int(score * width)
    bar = "█" * filled + "░" * (width - filled)
    return f"[{bar}] {score:.0%}"


def main():
    console.print()
    console.print(
        Panel.fit(
            "[bold cyan]AI Email Classifier — Demo[/bold cyan]\n"
            "[dim]Powered by Claude Haiku · Built by [link=https://ahmasoft.com]Ahmasoft[/link][/dim]",
            border_style="cyan",
        )
    )
    console.print()

    try:
        classifier = EmailClassifier()
    except ValueError as e:
        console.print(f"[red]Configuration error:[/red] {e}")
        sys.exit(1)

    console.print(f"[dim]Classifying {len(SAMPLE_EMAILS)} sample emails...[/dim]\n")

    results = []
    for i, email in enumerate(SAMPLE_EMAILS, 1):
        console.print(f"[dim]Processing email {i}/{len(SAMPLE_EMAILS)}...[/dim]", end="\r")
        try:
            result = classifier.classify(email["subject"], email["body"])
        except Exception as e:
            result = {
                "category": "error",
                "confidence": 0.0,
                "reason": str(e),
                "suggested_action": "Manual review needed",
            }
        results.append({**email, **result})

    console.print(" " * 50, end="\r")  # clear progress line

    # Results table
    table = Table(
        title="Classification Results",
        box=box.ROUNDED,
        border_style="cyan",
        show_lines=True,
        expand=True,
    )

    table.add_column("#", style="dim", width=3, justify="center")
    table.add_column("Subject", style="bold", min_width=30, max_width=45)
    table.add_column("Category", min_width=18)
    table.add_column("Confidence", min_width=18)
    table.add_column("Suggested Action", min_width=30)

    for i, r in enumerate(results, 1):
        cat = r["category"]
        color = CATEGORY_COLORS.get(cat, "white")
        icon = CATEGORY_ICONS.get(cat, "📧")

        # Truncate subject if long
        subj = r["subject"]
        if len(subj) > 43:
            subj = subj[:40] + "..."

        # Truncate action if long
        action = r["suggested_action"]
        if len(action) > 55:
            action = action[:52] + "..."

        table.add_row(
            str(i),
            subj,
            f"[{color}]{icon} {cat}[/{color}]",
            confidence_bar(r["confidence"]),
            action,
        )

    console.print(table)
    console.print()

    # Detailed breakdown panels
    console.print("[bold]Detailed Reasoning:[/bold]\n")
    for i, r in enumerate(results, 1):
        cat = r["category"]
        color = CATEGORY_COLORS.get(cat, "white")
        icon = CATEGORY_ICONS.get(cat, "📧")

        content = (
            f"[bold]Subject:[/bold] {r['subject']}\n"
            f"[bold]Category:[/bold] [{color}]{icon} {cat}[/{color}]\n"
            f"[bold]Confidence:[/bold] {r['confidence']:.0%}\n"
            f"[bold]Reason:[/bold] {r['reason']}\n"
            f"[bold]Action:[/bold] [green]{r['suggested_action']}[/green]"
        )

        console.print(
            Panel(content, title=f"Email {i}", border_style=color, expand=False)
        )
        console.print()

    # Summary
    from collections import Counter
    cats = Counter(r["category"] for r in results)
    avg_conf = sum(r["confidence"] for r in results) / len(results)

    console.print(
        Panel(
            f"[bold]Emails processed:[/bold] {len(results)}\n"
            f"[bold]Average confidence:[/bold] {avg_conf:.0%}\n"
            f"[bold]Categories found:[/bold] {', '.join(f'{k} ({v})' for k, v in cats.items())}",
            title="Summary",
            border_style="green",
            expand=False,
        )
    )
    console.print()
    console.print("[dim]Built by [link=https://ahmasoft.com]Ahmasoft[/link] — AI Automation Agency[/dim]\n")


if __name__ == "__main__":
    main()
