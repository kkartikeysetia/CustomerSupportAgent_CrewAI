# CustomerSupport AI — Multi-Agent Ticket Management System

A deployed customer-support ticketing platform with separate customer and admin portals. Customers can submit and track support requests, while the admin team can review tickets, inspect AI-generated analysis, monitor service metrics, and manage resolutions.

<!-- Replace USER_APP_URL with the actual deployed Customer Portal URL before pushing this README. -->

**Live demo:** [Customer Portal](https://assistmate-ai.streamlit.app/)  
**Admin Console:** Private deployment; access can be shared for a guided demo.

**Source code:** [GitHub Repository](https://github.com/kkartikeysetia/CustomerSupportAgent_CrewAI)

---

## Project Overview

CustomerSupport AI brings ticket intake, incident analysis, specialist routing, notifications, and operational reporting into one workflow. The project uses a sequential CrewAI workflow with five specialist agents to analyze incoming complaints and produce structured support and engineering findings. Ticket routing is handled by the application's manager-routing logic, and the resulting assignment and processing details are stored in PostgreSQL.

The system contains two Streamlit applications:

- **Customer Portal (`user_app.py`)** — submit a ticket, choose an issue category, and look up ticket status using an email address.
- **Admin Console (`admin_app.py`)** — review tickets, filter by status/severity/manager, inspect processing results and activity history, and resolve tickets.

## Features

### Customer Portal

- Submit tickets with customer details, issue title, description, and an optional category.
- Generate a unique ticket number and persist the ticket in PostgreSQL.
- View tickets and their current status through the My Tickets section.
- Receive ticket-submission and status-update emails when SMTP is configured.

### Admin Console

- Password-protected admin access.
- Dashboard metrics for total tickets, ticket status, severity, and average resolution time.
- Plotly visualizations for ticket status, severity distribution, and ticket creation trends.
- Filter tickets by status, severity, and assigned manager.
- Inspect ticket details, category, priority, severity, assigned manager, and assignment reason.
- Review ticket activity logs and stored CrewAI processing results.
- Manage ticket progress and record resolution details.
- View the configured specialist-manager directory and resend assignment notifications.

### AI-Assisted Ticket Processing

The sequential CrewAI workflow uses five agents:

1. **Incident Triage Lead** — reviews organization context and relevant historical incidents, and identifies risk hypotheses.
2. **Customer Support Analyst** — summarizes the complaint and assesses user impact, severity, priority, and category.
3. **SRE / Infrastructure Analyst** — examines possible infrastructure, networking, CDN, and operational causes and suggests mitigations.
4. **Backend & Data Analyst** — investigates backend components, data consistency, worker behavior, and possible code-level causes.
5. **Engineering Tech Lead** — synthesizes findings into an engineering action plan and recommended ownership.

The application also uses ticket-content-based manager-routing logic to map issues to the configured specialist roles. AI processing output is stored for later inspection in the Admin Console.

### Notifications

- SMTP-based email to notify a manager when a ticket is assigned.
- Customer email updates for ticket submission and status changes.
- Email delivery is optional and requires valid SMTP credentials.

## Technology Stack

| Area                      | Technologies                                                                                 |
| ------------------------- | -------------------------------------------------------------------------------------------- |
| Language                  | Python 3.12                                                                                  |
| UI                        | Streamlit                                                                                    |
| Multi-agent orchestration | CrewAI 1.8.1, sequential process                                                             |
| LLM integration           | EURI API through an OpenAI-compatible client; model configured through environment variables |
| Database                  | PostgreSQL on Neon                                                                           |
| Database access           | psycopg2-binary                                                                              |
| Data handling             | Pandas, NumPy, PyArrow                                                                       |
| Charts                    | Plotly                                                                                       |
| Notifications             | SMTP (for example, Gmail SMTP with an App Password)                                          |
| Configuration             | python-dotenv and Streamlit Community Cloud Secrets                                          |
| Hosting                   | Streamlit Community Cloud                                                                    |

> **Implementation note:** The current application is a Streamlit application that connects directly to Neon PostgreSQL through `database.py`. FastAPI and Redis appear in the organization-context description, but are not separate deployed services in this project version.

## Architecture

```mermaid
flowchart TD
    C[Customer] --> U[Customer Portal<br/>user_app.py]
    U --> TP[Ticket Processor<br/>ticket_processor.py]
    TP --> DB[(Neon PostgreSQL<br/>users, tickets, managers)]
    TP --> ROUTE[Ticket-content-based<br/>manager routing]
    TP --> CREW[CrewAI sequential workflow]
    CREW --> T[1. Incident Triage Lead]
    T --> S[2. Customer Support Analyst]
    S --> R[3. SRE / Infrastructure Analyst]
    R --> B[4. Backend & Data Analyst]
    B --> TL[5. Engineering Tech Lead]
    CREW <--> LLM[EURI LLM API]
    DB --> HIST[Past incident context]
    CREW --> RESULTS[(Agent results)]
    ROUTE --> DB
    TP --> MAIL[SMTP email notifications]
    A[Admin Console<br/>admin_app.py] --> DB
    A --> RESULTS
    A --> LOGS[(Ticket activity logs)]
```

### PostgreSQL Data Model

The database initialization creates and uses these tables:

| Table            | Purpose                                                                              |
| ---------------- | ------------------------------------------------------------------------------------ |
| `users`          | Customer name, email, and phone details                                              |
| `managers`       | Specialist manager records, roles, departments, and expertise                        |
| `tickets`        | Ticket description, category, severity, priority, assignment, status, and resolution |
| `ticket_logs`    | Ticket activity and audit history                                                    |
| `agent_results`  | Stored CrewAI processing output                                                      |
| `past_incidents` | Historical incident context used during analysis                                     |

Relationships include users-to-tickets, managers-to-tickets, and tickets-to-ticket-logs/agent-results.

## Live Deployment

The Customer Portal and Admin Console are deployed as separate Streamlit Community Cloud apps from the same GitHub repository. Both applications use the shared Neon PostgreSQL database and their own Streamlit app Secrets.

- **Customer Portal:** [Open the live app](https://assistmate-ai.streamlit.app/)
- **Admin Console:** Private app. Share access only with intended reviewers, or provide a recorded walkthrough/screenshots.

Streamlit Community Cloud free apps can hibernate after 12 hours without traffic. When a visitor opens a sleeping app, Streamlit displays a wake-up page; the visitor can select **“Yes, get this app back up!”** to start it. Allow extra time for the app to wake before a live walkthrough. See the [Streamlit app management documentation](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app).

## Run Locally

### Prerequisites

- Python 3.12
- Git
- A PostgreSQL database (the project is configured to use Neon)
- An EURI API key and endpoint for CrewAI analysis
- SMTP credentials if email notifications are required

### 1. Clone the repository

```bash
git clone https://github.com/kkartikeysetia/CustomerSupportAgent_CrewAI.git
cd CustomerSupportAgent_CrewAI
```

### 2. Create and activate a virtual environment

**Windows PowerShell**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python3.12 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

The root-level `requirements.txt` is used for local setup and Streamlit Community Cloud deployment.

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root. Use your own credentials; do not commit this file.

```env
OPENAI_API_KEY=your_euri_api_key
LLM_MODEL=gpt-4.1-nano
BASE_URL=https://api.customer.one/api/v1/euri

DATABASE_URL=your_neon_postgresql_connection_string

SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your_email@gmail.com
SMTP_PASSWORD=your_gmail_app_password
EMAIL_FROM=your_email@gmail.com

ADMIN_PASSWORD=replace_with_a_strong_password
```

`DATABASE_URL` should be copied from your own Neon project/branch connection details. Keep the SSL parameters supplied by Neon. Email settings are optional; email functions report failure when SMTP is not configured.

For Streamlit Community Cloud, add the same required values in each app's **Settings → Secrets** instead of uploading `.env` to GitHub.

### 5. Start the applications

Run the two apps in separate terminals from the repository root.

**Terminal 1 — Customer Portal**

```bash
python -m streamlit run user_app.py --server.port 8501
```

Open `http://localhost:8501`.

**Terminal 2 — Admin Console**

```bash
python -m streamlit run admin_app.py --server.port 8502
```

Open `http://localhost:8502`.

Alternatively, run the interactive launcher:

```bash
python utilities/launcher.py
```

The launcher starts one selected interface per run. To keep both interfaces running simultaneously, use the two-terminal commands above.

### Database initialization

On application startup, `Database.init_database()` creates the required tables and indexes if they do not exist, and inserts the default manager records if they are not already present. Existing records are not intended to be deleted during this initialization.

## Configuration Reference

| Variable         | Required             | Description                                    |
| ---------------- | -------------------- | ---------------------------------------------- |
| `OPENAI_API_KEY` | For AI analysis      | EURI API key used by the configured LLM client |
| `LLM_MODEL`      | No                   | LLM model name; defaults to `gpt-4.1-nano`     |
| `BASE_URL`       | No                   | EURI OpenAI-compatible API endpoint            |
| `DATABASE_URL`   | Yes                  | Neon PostgreSQL connection string              |
| `SMTP_SERVER`    | For email            | SMTP server hostname                           |
| `SMTP_PORT`      | For email            | SMTP server port; commonly `587`               |
| `SMTP_USERNAME`  | For email            | SMTP account username                          |
| `SMTP_PASSWORD`  | For email            | SMTP password or provider app password         |
| `EMAIL_FROM`     | No                   | Sender address; defaults to SMTP username      |
| `ADMIN_PASSWORD` | Yes for admin access | Admin dashboard password; set a strong value   |

## Project Structure

```text
CustomerSupportAgent_CrewAI/
├── user_app.py                  # Customer-facing Streamlit app
├── admin_app.py                 # Admin dashboard
├── ticket_processor.py          # Ticket processing and manager routing
├── agents.py                    # CrewAI agents and sequential tasks
├── database.py                  # Neon PostgreSQL operations and schema setup
├── email_service.py             # SMTP notifications
├── config.py                    # Environment variables and app configuration
├── requirements.txt             # Root dependency file for deployment
├── configuration/
│   └── requirements.txt         # Project dependency reference
├── utilities/
│   ├── launcher.py              # Interactive local app launcher
│   ├── test_api.py              # LLM API connectivity check
│   └── test_euronsupport.py     # API / integration test utility
├── docs/
│   ├── ARCHITECTURE.md          # Detailed architecture and database documentation
│   ├── PROJECT_SUMMARY.md       # Project summary
│   └── SETUP_GUIDE.md           # Setup guide
└── .gitignore
```

## Validation Checklist

After configuring the project, verify the following manually:

1. Both Streamlit applications start locally.
2. A customer can submit a ticket and receive a ticket number.
3. The ticket is stored in Neon PostgreSQL.
4. Ticket processing runs and the expected manager is assigned.
5. Severity, priority, assignment reason, and AI output are visible in the Admin Console.
6. Ticket activity logs are recorded.
7. An admin can add resolution details and mark a ticket resolved.
8. The updated status and resolution appear in the customer ticket view.
9. SMTP notifications work when valid SMTP settings are supplied.

## Security and Demo Notes

- Never commit `.env`, API keys, database connection strings, SMTP passwords, or Streamlit secrets.
- Use a strong `ADMIN_PASSWORD` for the deployed Admin Console and keep its access restricted.
- The current customer ticket lookup uses an email address; it does not implement email OTP verification. Use fictional/demo data in a publicly accessible demonstration and do not expose real customer information.
- Redact customer names, email addresses, ticket identifiers, and credentials from screenshots and recordings.

## Screenshots

```markdown
![Customer Portal](assets/screenshots/customer-portal.png)
![Admin Dashboard](assets/screenshots/admin-dashboard.png)
![Ticket Details and Assignment](assets/screenshots/admin-ticket-details.png)
![CrewAI Agent Results](assets/screenshots/email-notification.png)
```

## Future Improvements

- Add verified customer authentication (for example, email OTP) before displaying ticket history.
- Add automated tests for routing rules, database operations, and ticket lifecycle transitions.
- Add role-based admin access and stronger audit controls.
- Consider a dedicated API layer if the application later needs integrations beyond the current Streamlit interfaces.

---

Built as a portfolio project using Python, CrewAI, Streamlit, PostgreSQL, and Neon.
