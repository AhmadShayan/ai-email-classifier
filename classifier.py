"""
classifier.py — EmailClassifier using Anthropic Claude API

Classifies business emails by intent category with confidence scoring
and suggested actions. Uses Claude Haiku for fast, cost-effective inference.
"""

import os
import json
import re
from typing import Optional
import anthropic
from dotenv import load_dotenv

load_dotenv()

# Supported classification categories
CATEGORIES = [
    "sales_inquiry",
    "support_request",
    "complaint",
    "invoice_payment",
    "partnership",
    "spam",
    "other",
]

CATEGORY_DESCRIPTIONS = {
    "sales_inquiry": "Prospect asking about products, pricing, demos, or services",
    "support_request": "Existing customer needing help with a product or service",
    "complaint": "Customer expressing dissatisfaction or reporting a problem",
    "invoice_payment": "Invoice, payment confirmation, billing question, or financial matter",
    "partnership": "Business collaboration, affiliate, reseller, or co-marketing proposal",
    "spam": "Unsolicited promotional content, phishing, or irrelevant mass email",
    "other": "Does not fit any of the above categories",
}

SYSTEM_PROMPT = """You are an expert business email classifier. Your task is to analyze email subject lines and body text, then classify them into exactly one business intent category.

Available categories:
{categories}

You must respond with a valid JSON object containing these exact fields:
- "category": one of the category keys listed above (string)
- "confidence": your confidence level from 0.0 to 1.0 (float, two decimal places)
- "reason": a brief 1-2 sentence explanation of why you chose this category (string)
- "suggested_action": a concrete, specific next step the recipient should take (string)

Rules:
- Respond ONLY with the JSON object — no markdown, no explanation outside the JSON
- Be decisive: if in doubt, choose the most likely category rather than defaulting to "other"
- confidence should reflect genuine uncertainty; 0.95+ means very obvious, 0.5-0.7 means ambiguous
- suggested_action should be specific and actionable (e.g., "Reply within 24h with pricing sheet" not just "Reply")
"""


class EmailClassifier:
    """
    Classifies emails by business intent using Claude Haiku.

    Usage:
        classifier = EmailClassifier()
        result = classifier.classify(
            subject="Interested in your automation services",
            body="Hi, I run an e-commerce store and I'm interested in automating..."
        )
        # result = {
        #   "category": "sales_inquiry",
        #   "confidence": 0.94,
        #   "reason": "...",
        #   "suggested_action": "..."
        # }
    """

    def __init__(self, api_key: Optional[str] = None, model: str = "claude-haiku-4-5-20251001"):
        """
        Initialize the classifier.

        Args:
            api_key: Anthropic API key. Defaults to ANTHROPIC_API_KEY env var.
            model: Claude model to use. Defaults to claude-haiku-4-5-20251001 (fast + cheap).
        """
        key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not key:
            raise ValueError(
                "ANTHROPIC_API_KEY is required. Set it in your .env file or pass it directly."
            )
        self.client = anthropic.Anthropic(api_key=key)
        self.model = model

        # Build the formatted system prompt once
        category_list = "\n".join(
            f'- "{k}": {v}' for k, v in CATEGORY_DESCRIPTIONS.items()
        )
        self.system_prompt = SYSTEM_PROMPT.format(categories=category_list)

    def classify(self, subject: str, body: str) -> dict:
        """
        Classify a single email by subject and body.

        Args:
            subject: Email subject line.
            body: Email body text (plain text preferred; HTML is stripped automatically).

        Returns:
            dict with keys: category, confidence, reason, suggested_action

        Raises:
            ValueError: If the API returns unparseable output.
            anthropic.APIError: On API-level errors.
        """
        # Basic HTML strip if body looks like HTML
        clean_body = re.sub(r"<[^>]+>", " ", body).strip()
        clean_body = re.sub(r"\s+", " ", clean_body)

        # Truncate very long emails to avoid token waste (keep first 1500 chars)
        if len(clean_body) > 1500:
            clean_body = clean_body[:1500] + "... [truncated]"

        user_message = f"Subject: {subject}\n\nBody:\n{clean_body}"

        message = self.client.messages.create(
            model=self.model,
            max_tokens=400,
            system=self.system_prompt,
            messages=[{"role": "user", "content": user_message}],
        )

        raw_response = message.content[0].text.strip()
        return self._parse_response(raw_response)

    def _parse_response(self, raw: str) -> dict:
        """
        Parse and validate the JSON response from Claude.

        Args:
            raw: Raw text response from the model.

        Returns:
            Validated classification dict.

        Raises:
            ValueError: If JSON is invalid or required fields are missing.
        """
        # Strip markdown code fences if present
        raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.MULTILINE)
        raw = re.sub(r"```\s*$", "", raw, flags=re.MULTILINE).strip()

        try:
            data = json.loads(raw)
        except json.JSONDecodeError as e:
            raise ValueError(f"Claude returned invalid JSON: {e}\nRaw response: {raw}") from e

        # Validate required fields
        required = {"category", "confidence", "reason", "suggested_action"}
        missing = required - set(data.keys())
        if missing:
            raise ValueError(f"Missing fields in response: {missing}")

        # Validate category
        if data["category"] not in CATEGORIES:
            # Attempt a fuzzy fallback
            data["category"] = "other"

        # Clamp confidence to [0, 1]
        data["confidence"] = max(0.0, min(1.0, float(data["confidence"])))

        return {
            "category": str(data["category"]),
            "confidence": round(data["confidence"], 2),
            "reason": str(data["reason"]),
            "suggested_action": str(data["suggested_action"]),
        }

    def classify_batch(self, emails: list[dict]) -> list[dict]:
        """
        Classify multiple emails. Each dict must have 'subject' and 'body' keys.

        Args:
            emails: List of dicts with 'subject' and 'body' keys.

        Returns:
            List of result dicts, each with original email data plus classification fields.
        """
        results = []
        for email in emails:
            result = dict(email)
            try:
                classification = self.classify(
                    subject=email.get("subject", ""),
                    body=email.get("body", email.get("email_body", "")),
                )
                result.update(classification)
            except Exception as e:
                result.update(
                    {
                        "category": "error",
                        "confidence": 0.0,
                        "reason": f"Classification failed: {str(e)}",
                        "suggested_action": "Manually review this email",
                    }
                )
            results.append(result)
        return results
