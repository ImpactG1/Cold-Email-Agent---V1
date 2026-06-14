# Cold Email Sender AI Agent

Sends personalized recruiter cold emails from an Excel prospect list using your own email template, with resume attached.

## Excel Column Format

Your spreadsheet must include these columns (exact names):

| Column | Description |
|--------|-------------|
| `row_num` | Row identifier |
| `prospect_full_name` | Recruiter's full name |
| `prospect_company_name` | Their company |
| `contact_professions_email` | Their email address |

The agent automatically adds tracking columns: `email_status`, `sent_at`, `email_subject`, `error_message`.

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure credentials

```bash
copy .env.example .env
```

Edit `.env` with your Groq API key, SMTP settings, and resume path.

### 3. Add your cold email template

Edit `config/email_template.txt` with your own template. Format:

```text
Subject: Your subject with {{prospect_first_name}}

---
Hi {{prospect_first_name}},

Your email body here...
Use {{sender_name}}, {{prospect_company_name}}, etc.

Best,
{{sender_name}}
```

### 4. Add your resume

Place your resume at `data/resume.pdf` (or set `RESUME_PATH` in `.env`).

### 5. Fill in your profile

Edit `config/user_profile.yaml` with your name, skills, and links.

### 6. Add prospects

Place your Excel file at `data/prospects.xlsx`, or generate a sample:

```bash
python agent.py --init
```

### 7. Preview emails (dry run)

```bash
python agent.py --dry-run
```

### 8. Send emails

```bash
python agent.py --send
```

## Template Placeholders

Use `{{placeholder}}` in your template. Available variables:

| Placeholder | Value |
|-------------|-------|
| `{{prospect_first_name}}` | First name from Excel |
| `{{prospect_full_name}}` | Full name from Excel |
| `{{prospect_company_name}}` | Company from Excel |
| `{{contact_email}}` | Recruiter email from Excel |
| `{{sender_name}}` | Your name |
| `{{sender_email}}` | Your email |
| `{{current_role}}` | Your current role |
| `{{target_role}}` | Role you're seeking |
| `{{years_experience}}` | Years of experience |
| `{{skills}}` | Comma-separated skills |
| `{{highlights}}` | Comma-separated highlights |
| `{{portfolio_url}}` | Portfolio link |
| `{{linkedin_url}}` | LinkedIn link |
| `{{resume_filename}}` | Resume file name |
| `{{personalized_line}}` | AI-generated opener (Groq, optional) |

Add `{{personalized_line}}` anywhere in your template only if you want Groq to generate a custom opening sentence per recruiter. Otherwise, no API calls are made.

## Commands

| Command | Description |
|---------|-------------|
| `python agent.py --init` | Create sample Excel with correct columns |
| `python agent.py --dry-run` | Preview emails without sending |
| `python agent.py --send` | Send emails with resume attached |
| `python agent.py -f path/to/file.xlsx` | Use a custom Excel file |
| `python agent.py --limit 5` | Process only first 5 prospects |
| `python agent.py --row 3` | Process only row_num 3 |

## Gmail Setup

1. Enable 2-Factor Authentication on your Google account
2. Create an [App Password](https://myaccount.google.com/apppasswords)
3. Set in `.env`:
   ```
   SMTP_HOST=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USER=your.email@gmail.com
   SMTP_PASSWORD=your-16-char-app-password
   ```

## Project Structure

```
Cold Email/
├── agent.py
├── config/
│   ├── email_template.txt   # Your cold email template
│   └── user_profile.yaml    # Your profile for placeholders
├── data/
│   ├── prospects.xlsx       # Recruiter list
│   └── resume.pdf           # Resume attachment
└── src/
    ├── template_renderer.py # Template + optional Groq
    └── email_sender.py      # SMTP with resume attachment
```
