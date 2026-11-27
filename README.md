# Multi-Faceted Cybersecurity and Image Authentication

A BSc project that brings three kinds of assessment into one Flask application. A user can submit a website address, an email address or an image and keep a history of the results. Cyber team staff can review findings and discuss them with the user. Administrators manage staff and respond to complaints.

## Problem and approach

A suspicious domain name, an unusual email username and a low-detail image provide different kinds of evidence. The application applies a separate set of rules to each input, saves the result in MySQL and gives reviewers a way to follow up.

| Assessment | What the implementation checks | Meaning of the result |
| --- | --- | --- |
| Website | URL syntax, domain suffix, hostname and path length, query complexity, selected brand-name patterns and DNS resolution | Returns `Fake`, `Suspicious`, `Real` or `Unknown`. DNS failure can flag a legitimate domain. The application does not fetch the submitted page. |
| Email | Address format, disposable-domain substrings, username patterns, character sequences and selected suffixes | Returns `Fake` or `Real`. These labels describe a pattern match. Mailbox existence and ownership remain unverified. |
| Image | A 256-bin histogram for each of the first three channels, with the mean Shannon entropy measured using natural logarithms | A mean below 5.0 yields `Fake`. Images with fewer than three channels follow the original `Real` fallback. Entropy alone cannot establish authorship, editing history or authenticity. |

## Review workflows

- **Users** register, submit assessments, read staff messages, reply, rate staff and file complaints.
- **Cyber team staff** review users and assessments labeled `Fake`, send messages, record a follow-up action, update their profiles and read ratings. A website labeled `Suspicious` is visible in the user's history but falls outside the staff view's filter.
- **Administrators** manage cyber team accounts, inspect users’ assessment histories and reply to complaints.

## Technology and structure

Python and Flask serve Jinja templates. MySQL Connector/Python handles storage. Pillow decodes images, NumPy calculates channel histograms, and tldextract identifies domain suffixes. The interface uses Bootstrap and the PhotoFolio template.

```text
main.py           Flask application, access checks and administrator CLI
public.py         Registration, login, logout and email-based password recovery
user.py           Assessment rules, submissions, replies and ratings
staff.py          Cyber team review and follow-up
admin.py          Staff management, assessment review and complaint replies
database.py       MySQL connection, parameter binding and transactions
schema.sql        Empty database schema
templates/        Jinja pages and shared headers and footer
static/           Interface assets and vendor notices
instance/uploads/ Private image storage created on first upload
```

## Local installation

Use Python with a virtual environment and a running MySQL 8 server. From the project directory, run the following commands in PowerShell.

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `.env` in a local editor. Set `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` and `DB_PASSWORD` for your MySQL instance. Generate a local signing key with the command below, which writes the key directly to the blank `SECRET_KEY` setting.

```powershell
.\.venv\Scripts\python -c "from pathlib import Path; import secrets; p=Path('.env'); p.write_text(p.read_text().replace('SECRET_KEY=\n', 'SECRET_KEY='+secrets.token_hex(32)+'\n', 1))"
```

### Database configuration

Create a fresh database named `multifaceted_cyber_secure` (or use the name configured in `.env`). Use a database administrator for schema setup and a separate application account with `SELECT`, `INSERT`, `UPDATE` and `DELETE` rights on that database. From the project directory, open the MySQL client with your schema administrator account and enter the following.

```sql
CREATE DATABASE multifaceted_cyber_secure CHARACTER SET utf8mb4;
USE multifaceted_cyber_secure;
SOURCE schema.sql
```

The schema starts empty. Create the first administrator with the CLI, which prompts privately for a password. Register a user from the login site's registration page and add staff from the administrator's staff management page.

```powershell
.\.venv\Scripts\python -m flask --app main create-admin project-admin
.\.venv\Scripts\python -m flask --app main run --port 5096
```

Open `http://localhost:5096/`. The Flask CLI loads the local `.env` through python-dotenv. For user password recovery, set `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER` and `SMTP_PASSWORD` for a sender account that supports authenticated STARTTLS. Recovery is unavailable until configured.

## Security and limitations

- Passwords are hashed using Werkzeug. Database queries bind input as parameters. Signed sessions, role checks and form tokens protect the account workflows. Password recovery uses an expiring, attempt-limited verification code.
- Uploaded images are decoded and saved as PNGs under generated names outside the public static directory. An authenticated route checks access before serving an image. The request limit is 8 MiB and the decoded image limit is 12 million pixels.
- Staff and administrators can view personal information as part of their review duties. Use synthetic identities and inputs for demonstrations. Keep the database, `.env` and runtime uploads private.
- The website check sends a DNS lookup through the host's resolver. External font requests on the interface may contact Google. The domain parser uses its bundled suffix list.
- These hand-written rules can produce false positives and false negatives. The project includes no labeled evaluation dataset or measured accuracy. A `Real` result cannot establish that a site, sender or image is trustworthy.
- The documented run command starts a local development server. Internet deployment would require a production server, HTTPS, abuse controls for login and recovery, and a retention policy for submissions.

## Credits

Project design attribution is retained in the application footer. The interface incorporates BootstrapMade's PhotoFolio design and bundled frontend libraries. Their existing notices apply. [PhotoFolio](https://bootstrapmade.com/photofolio-bootstrap-photography-website-template/) · [BootstrapMade license](https://bootstrapmade.com/license/)
