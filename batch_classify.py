"""
batch_classify.py — CLI tool for batch email classification from CSV

Usage:
    python batch_classify.py --input leads.csv --output classified.csv
    python batch_classify.py --input emails.csv --output results.csv --delay 1.0
"""

import argparse
import sys
import time
import os
import pandas as pd
from tqdm import tqdm
from dotenv import load_dotenv

from classifier import EmailClassifier

load_dotenv()

# Default column name mappings (flexible CSV support)
SUBJECT_COLUMNS = ["subject", "Subject", "email_subject", "Subject Line"]
BODY_COLUMNS = ["body", "Body", "email_body", "Email Body", "message", "Message", "content"]


def find_column(df: pd.DataFrame, candidates: list[str]) -> str | None:
    """Return the first matching column name from the DataFrame."""
    for col in candidates:
        if col in df.columns:
            return col
    return None


def main():
    parser = argparse.ArgumentParser(
        description="Batch classify emails from CSV using Claude AI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python batch_classify.py --input leads.csv --output classified.csv
  python batch_classify.py --input emails.csv --output results.csv --delay 1.0 --skip-errors

CSV Requirements:
  Must have a subject column (subject, Subject, email_subject)
  Must have a body column (body, Body, email_body, message, content)
        """,
    )
    parser.add_argument("--input", "-i", required=True, help="Input CSV file path")
    parser.add_argument("--output", "-o", required=True, help="Output CSV file path")
    parser.add_argument(
        "--delay",
        "-d",
        type=float,
        default=0.5,
        help="Delay in seconds between API calls (default: 0.5)",
    )
    parser.add_argument(
        "--skip-errors",
        action="store_true",
        help="Continue processing if a row fails (marks category as 'error')",
    )
    parser.add_argument(
        "--model",
        default="claude-haiku-4-5-20251001",
        help="Claude model to use (default: claude-haiku-4-5-20251001)",
    )
    args = parser.parse_args()

    # Validate input file
    if not os.path.exists(args.input):
        print(f"Error: Input file '{args.input}' not found.", file=sys.stderr)
        sys.exit(1)

    # Load CSV
    print(f"Loading {args.input}...")
    try:
        df = pd.read_csv(args.input)
    except Exception as e:
        print(f"Error reading CSV: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"Loaded {len(df)} rows.")

    # Detect columns
    subject_col = find_column(df, SUBJECT_COLUMNS)
    body_col = find_column(df, BODY_COLUMNS)

    if not subject_col:
        print(
            f"Error: No subject column found. Expected one of: {SUBJECT_COLUMNS}",
            file=sys.stderr,
        )
        sys.exit(1)
    if not body_col:
        print(
            f"Error: No body column found. Expected one of: {BODY_COLUMNS}",
            file=sys.stderr,
        )
        sys.exit(1)

    print(f"Using columns: subject='{subject_col}', body='{body_col}'")

    # Initialize classifier
    try:
        classifier = EmailClassifier(model=args.model)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    # Add output columns
    df["category"] = ""
    df["confidence"] = 0.0
    df["reason"] = ""
    df["suggested_action"] = ""

    # Process rows
    error_count = 0
    print(f"\nClassifying {len(df)} emails (delay={args.delay}s between calls)...\n")

    with tqdm(total=len(df), unit="email", bar_format="{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}]") as pbar:
        for idx, row in df.iterrows():
            subject = str(row[subject_col]) if pd.notna(row[subject_col]) else ""
            body = str(row[body_col]) if pd.notna(row[body_col]) else ""

            try:
                result = classifier.classify(subject=subject, body=body)
                df.at[idx, "category"] = result["category"]
                df.at[idx, "confidence"] = result["confidence"]
                df.at[idx, "reason"] = result["reason"]
                df.at[idx, "suggested_action"] = result["suggested_action"]
            except Exception as e:
                error_count += 1
                if args.skip_errors:
                    df.at[idx, "category"] = "error"
                    df.at[idx, "confidence"] = 0.0
                    df.at[idx, "reason"] = f"Error: {str(e)}"
                    df.at[idx, "suggested_action"] = "Manual review needed"
                    pbar.set_postfix(errors=error_count)
                else:
                    print(f"\nError on row {idx}: {e}", file=sys.stderr)
                    print("Use --skip-errors to continue past failures.", file=sys.stderr)
                    sys.exit(1)

            pbar.update(1)

            # Rate limiting delay
            if idx < len(df) - 1:
                time.sleep(args.delay)

    # Save output
    df.to_csv(args.output, index=False)
    print(f"\nDone. Results saved to '{args.output}'")

    # Summary stats
    if "category" in df.columns and len(df) > 0:
        print("\nCategory Distribution:")
        counts = df["category"].value_counts()
        for cat, count in counts.items():
            pct = (count / len(df)) * 100
            print(f"  {cat:<20} {count:>4} ({pct:.1f}%)")

        avg_confidence = df[df["confidence"] > 0]["confidence"].mean()
        print(f"\nAverage confidence: {avg_confidence:.2f}")
        if error_count > 0:
            print(f"Errors encountered: {error_count}")


if __name__ == "__main__":
    main()
