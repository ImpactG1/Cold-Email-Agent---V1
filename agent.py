#!/usr/bin/env python3
"""
Cold Email Sender AI Agent
Sends personalized recruiter outreach emails from an Excel prospect list.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from src.config import load_config
from src.template_renderer import TemplateRenderer
from src.email_sender import EmailSender
from src.excel_handler import ExcelHandler, create_sample_excel

console = Console()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="AI Cold Email Agent — send personalized emails to job recruiters"
    )
    parser.add_argument(
        "--file",
        "-f",
        type=Path,
        default=Path("data/prospects.xlsx"),
        help="Path to Excel file with prospect data (default: data/prospects.xlsx)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview emails without sending (overrides .env DRY_RUN=false)",
    )
    parser.add_argument(
        "--send",
        action="store_true",
        help="Actually send emails (overrides .env DRY_RUN=true)",
    )
    parser.add_argument(
        "--limit",
        "-n",
        type=int,
        default=0,
        help="Max number of emails to process (0 = all)",
    )
    parser.add_argument(
        "--include-sent",
        action="store_true",
        help="Re-process rows already marked as sent",
    )
    parser.add_argument(
        "--init",
        action="store_true",
        help="Create a sample Excel file at data/prospects.xlsx",
    )
    parser.add_argument(
        "--row",
        type=int,
        default=0,
        help="Process only a specific row_num from the sheet",
    )
    return parser.parse_args()


def preview_email(
    prospect_name: str, company: str, email: str, subject: str, body: str, attachment_note: str
) -> None:
    console.print()
    console.print(Panel.fit(f"[bold]To:[/] {prospect_name} <{email}>\n[bold]Company:[/] {company}"))
    console.print(
        Panel(
            f"[bold cyan]{subject}[/]\n\n{body}\n\n[dim]{attachment_note}[/]",
            title="Email Preview",
            border_style="green",
        )
    )


def run_agent(args: argparse.Namespace) -> int:
    if args.init:
        output = Path("data/prospects.xlsx")
        create_sample_excel(output)
        console.print(f"[green]OK[/] Sample Excel created at [bold]{output}[/]")
        console.print("Required columns: row_num, prospect_full_name, prospect_company_name, contact_professions_email")
        return 0

    try:
        config = load_config()
    except (ValueError, FileNotFoundError) as e:
        console.print(f"[red]Configuration error:[/] {e}")
        return 1

    if args.dry_run:
        config.dry_run = True
    elif args.send:
        config.dry_run = False

    excel_path = args.file
    if not excel_path.exists():
        console.print(f"[red]Excel file not found:[/] {excel_path}")
        console.print("Run [bold]python agent.py --init[/] to create a sample file.")
        return 1

    handler = ExcelHandler(excel_path)
    renderer = TemplateRenderer(config)
    sender = EmailSender(config)

    try:
        prospects = handler.load_prospects(skip_sent=not args.include_sent)
    except ValueError as e:
        console.print(f"[red]Excel error:[/] {e}")
        return 1

    if args.row:
        prospects = [p for p in prospects if p.row_num == args.row]
        if not prospects:
            console.print(f"[yellow]No prospect found with row_num={args.row}[/]")
            return 1

    if args.limit > 0:
        prospects = prospects[: args.limit]

    if not prospects:
        console.print("[yellow]No prospects to process. All may already be sent.[/]")
        return 0

    mode = "[yellow]DRY RUN[/]" if config.dry_run else "[red]LIVE SEND[/]"
    console.print(Panel.fit(f"Cold Email Agent — {mode}\nProspects to process: {len(prospects)}"))

    stats = {"sent": 0, "failed": 0, "skipped": 0}

    for i, prospect in enumerate(prospects, start=1):
        console.rule(f"[{i}/{len(prospects)}] Row {prospect.row_num}: {prospect.prospect_full_name}")

        if not prospect.is_valid:
            console.print("[yellow]Skipped - missing name, company, or valid email[/]")
            handler.update_prospect(prospect, "skipped", error="Invalid prospect data")
            stats["skipped"] += 1
            continue

        try:
            email_content = renderer.generate(prospect)
            subject = email_content["subject"]
            body = email_content["body"]
            attachment_note = sender.resume_attachment_note()

            preview_email(
                prospect.prospect_full_name,
                prospect.prospect_company_name,
                prospect.contact_professions_email,
                subject,
                body,
                attachment_note,
            )

            sender.send(prospect, subject, body)

            status = "sent" if not config.dry_run else "previewed"
            handler.update_prospect(prospect, status, subject=subject)
            stats["sent" if not config.dry_run else "sent"] += 1

            if config.dry_run:
                console.print("[green]OK[/] Email generated (dry run - not sent)")
            else:
                console.print("[green]OK[/] Email sent successfully")

        except Exception as e:
            console.print(f"[red]Failed:[/] {e}")
            handler.update_prospect(prospect, "failed", error=str(e))
            stats["failed"] += 1

        if i < len(prospects) and not config.dry_run:
            console.print(f"[dim]Waiting {config.email_delay_seconds}s before next email...[/]")
            time.sleep(config.email_delay_seconds)

    table = Table(title="Run Summary")
    table.add_column("Status", style="cyan")
    table.add_column("Count", justify="right")
    for label, key in [("Sent/Previewed", "sent"), ("Failed", "failed"), ("Skipped", "skipped")]:
        table.add_row(label, str(stats[key]))
    console.print(table)

    if config.dry_run:
        console.print("\n[bold]Dry run complete.[/] To send for real: [bold]python agent.py --send[/]")

    return 0 if stats["failed"] == 0 else 1


def main() -> None:
    sys.exit(run_agent(parse_args()))


if __name__ == "__main__":
    main()
