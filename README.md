# AI Email Classifier

> Classify business emails by intent using Claude Haiku. Get structured output: category, confidence score, reasoning, and a suggested action — for every email.

## What It Does

Paste an email subject and body → get back:

```json
{
  "category": "sales_inquiry",
  "confidence": 0.94,
  "reason": "The sender is asking about pricing and services for their e-commerce automation needs.",
  "suggested_action": "Reply within 24 hours with a discovery call link and service overview PDF."
}
```

**Classification categories:**
| Category | Description |
|---|---|
| `sales_inquiry` | Prospects asking about services or pricing |
| `support_request` | Customers needing help |
| `complaint` | Dissatisfied customers |
| `invoice_payment` | Billing and payment matters |
| `partnership` | Collaboration proposals |
| `spam` | Unsolicited / irrelevant |
| `other` | Doesn't fit any above |

---

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure API key

```bash
cp .env.example .env
# Edit .env and add your Anthropic API key
```

Get an API key at [console.anthropic.com](https://console.anthropic.com).

### 3. Run the demo

```bash
python demo.py
```

---

## Usage

### Single email (Python API)

```python
from classifier import EmailClassifier

classifier = EmailClassifier()

result = classifier.classify(
    subject="Interested in automating our onboarding",
    body="Hi, I'm the ops manager at a 80-person SaaS company..."
)

print(result["category"])         # "sales_inquiry"
print(result["confidence"])       # 0.94
print(result["suggested_action"]) # "Schedule a discovery call..."
```

### Batch classification (CLI)

```bash
python batch_classify.py --input your_emails.csv --output classified.csv
```

Your CSV needs two columns: `subject` and `body` (or `email_body`).

**Optional flags:**
```
--delay 1.0       # Seconds between API calls (default: 0.5)
--skip-errors     # Continue if a row fails
--model <name>    # Claude model to use (default: claude-haiku-4-5-20251001)
```

**Sample output CSV columns:**
`subject | body | category | confidence | reason | suggested_action`

### Test with sample data

```bash
python batch_classify.py --input sample_emails.csv --output classified.csv
```

---

## File Structure

```
ai-email-classifier/
  classifier.py        # EmailClassifier class — import this in your own code
  batch_classify.py    # CLI for processing CSV files
  demo.py              # Interactive demo with rich terminal output
  sample_emails.csv    # 10 test emails across all categories
  requirements.txt
  .env.example
  .gitignore
  README.md
```

---

## Performance & Cost

- **Model:** Claude Haiku (fastest, cheapest Claude model)
- **Speed:** ~1–2 seconds per email
- **Cost:** ~$0.0003–0.0005 per email (as of early 2026)
- **Batch of 1,000 emails:** ~$0.30–$0.50

---

## Integrating into Your Workflow

The `EmailClassifier` class is designed to be imported anywhere:

```python
from classifier import EmailClassifier

classifier = EmailClassifier()  # reads ANTHROPIC_API_KEY from env

# In a Flask/FastAPI route
@app.post("/classify")
def classify_endpoint(req):
    return classifier.classify(req.subject, req.body)

# In an n8n Code node (via subprocess)
# Or call this as a subprocess from any other tool
```

---

## Requirements

- Python 3.11+
- Anthropic API key ([get one here](https://console.anthropic.com))

---

## License

MIT

---

> Built by [Ahmasoft](https://ahmasoft.com) — AI Automation Agency
