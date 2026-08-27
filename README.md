# RecoverIQ

## AI-Powered Payment Failure Recovery System

RecoverIQ is a payment recovery platform designed to detect failed Razorpay payments, analyze the failure, estimate the likelihood of recovery, and recommend an appropriate recovery action.

The application combines a FastAPI backend, Razorpay payment processing, webhook-based failure detection, recovery analysis, SQLite database storage, and a web dashboard.

---

# Table of Contents

- [Overview](#overview)
- [Problem Statement](#problem-statement)
- [Solution](#solution)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Payment Recovery Flow](#payment-recovery-flow)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Environment Configuration](#environment-configuration)
- [Running the Application](#running-the-application)
- [Opening the Dashboard](#opening-the-dashboard)
- [Razorpay Configuration](#razorpay-configuration)
- [Webhook Configuration](#webhook-configuration)
- [API Documentation](#api-documentation)
- [Testing the Application](#testing-the-application)
- [Recovery Case Management](#recovery-case-management)
- [Database](#database)
- [Duplicate Webhook Protection](#duplicate-webhook-protection)
- [Security](#security)
- [Troubleshooting](#troubleshooting)
- [GitHub Setup](#github-setup)
- [Future Improvements](#future-improvements)
- [License](#license)

---

# Overview

Failed payments represent potential lost revenue for businesses.

RecoverIQ provides a centralized system for identifying failed payments and determining what action should be taken to recover them.

For every failed payment, the system can determine:

- Failure type
- Failure diagnosis
- Recovery probability
- Recovery priority
- Recommended recovery action
- Recommended retry time
- Recovery strategy
- Customer communication message

The resulting recovery case is stored in the database and displayed on the dashboard.

---

# Problem Statement

A payment failure does not always mean that a customer is permanently lost.

Payments can fail because of:

- Customer cancellation
- Insufficient funds
- Temporary technical problems
- Authentication problems
- Payment method rejection
- Other unidentified failures

Without a recovery workflow, these failed transactions can become lost revenue.

RecoverIQ addresses this problem by automatically analyzing failed payments and presenting actionable recovery recommendations.

---

# Solution

The application follows this process:

```text
Customer
   |
   v
Razorpay Payment
   |
   v
Payment Successful / Failed
   |
   v
Razorpay Webhook
   |
   v
FastAPI Backend
   |
   v
Webhook Signature Verification
   |
   v
Duplicate Payment Check
   |
   v
Payment Failure Analysis
   |
   v
Recovery Case
   |
   v
SQLite Database
   |
   v
Recovery Dashboard
   |
   +-------------------+
   |                   |
   v                   v
Retry Payment      Send Message
   |
   v
Mark Recovered

Key Features
Payment Processing
Razorpay test-mode payment integration
Razorpay order creation
Payment failure handling
Payment metadata processing
Webhook Processing
Razorpay payment.failed webhook support
Webhook signature verification
Payment failure extraction
Duplicate webhook protection
AI Failure Analysis

RecoverIQ analyzes payment failure information and generates:

Failure classification
Diagnosis
Recovery probability
Priority
Recommended action
Retry timing
Recovery strategy
Customer message

The system also includes a rule-based fallback analysis mechanism so that the recovery workflow can continue if the external AI service is unavailable.

Recovery Management

The dashboard allows operators to:

View recovery cases
View individual recovery case details
Retry a payment
Send a customer recovery message
Mark a recovery case as recovered
Dashboard

The dashboard provides:

Total failed payments
Revenue at risk
High-priority cases
Estimated recoverable revenue
Open recovery cases
Recovered cases
System Architecture
                         +----------------------+
                         |       Customer       |
                         |   Payment Checkout   |
                         +----------+-----------+
                                    |
                                    v
                         +----------------------+
                         |       Razorpay       |
                         |    Payment Gateway   |
                         +----------+-----------+
                                    |
                             payment.failed
                                    |
                                    v
                         +----------------------+
                         |       FastAPI        |
                         |       Backend        |
                         +----------+-----------+
                                    |
                                    v
                         +----------------------+
                         |  Webhook Signature   |
                         |     Verification     |
                         +----------+-----------+
                                    |
                                    v
                         +----------------------+
                         |   Duplicate Payment  |
                         |        Check         |
                         +----------+-----------+
                                    |
                                    v
                         +----------------------+
                         |   AI Failure         |
                         |      Analysis        |
                         +----------+-----------+
                                    |
                                    v
                         +----------------------+
                         |    Recovery Case     |
                         +----------+-----------+
                                    |
                                    v
                         +----------------------+
                         |        SQLite        |
                         |       Database       |
                         +----------+-----------+
                                    |
                                    v
                         +----------------------+
                         |      Dashboard       |
                         +----------------------+
Payment Recovery Flow
Step 1: Create Order

The frontend sends an order request to:

POST /orders

The backend creates a Razorpay order.

Step 2: Customer Attempts Payment

The customer attempts to complete the payment using Razorpay Test Mode.

Step 3: Payment Failure

If the payment fails, Razorpay generates a:

payment.failed

event.

Step 4: Webhook

Razorpay sends the event to:

POST /webhooks/razorpay
Step 5: Webhook Signature Verification

The backend verifies the Razorpay webhook signature before processing the event.

Invalid webhook signatures are rejected.

Step 6: Duplicate Payment Check

The backend checks whether the Razorpay payment ID already exists in the recovery database.

If the payment has already been processed, the AI analysis is skipped.

Webhook Received
       |
       v
Payment ID
       |
       v
Already Exists?
     /       \
   YES        NO
    |          |
    v          v
 Skip AI    AI Analysis
    |          |
    v          v
 Return     Create Case
Step 7: AI Failure Analysis

The payment failure is analyzed.

The analysis produces information such as:

Failure Type:
customer_cancelled

Diagnosis:
The customer started the payment but did not
complete the transaction.

Recovery Probability:
78%

Priority:
high

Recommended Action:
retry_payment

Retry After:
15 minutes
Step 8: Recovery Case Creation

The payment information and recovery analysis are stored as a recovery case.

Each recovery case receives a unique case ID.

Example:

REC-20260827142649223095
Step 9: Dashboard

The recovery case becomes available on the RecoverIQ dashboard.

The operator can then perform recovery actions.

Technology Stack
Backend
Python
FastAPI
Uvicorn
SQLAlchemy
Pydantic
Payment Gateway
Razorpay
AI
Google Gemini
Rule-based fallback analysis
Database
SQLite
SQLAlchemy ORM
Frontend
HTML
CSS
JavaScript
Development and Testing
Visual Studio Code
Git
GitHub
ngrok
Razorpay Test Mode
Project Structure
RecoverIQ/
|
+-- backend/
|   |
|   +-- app/
|       |
|       +-- main.py
|       +-- database.py
|       +-- config.py
|       |
|       +-- models/
|       |   |
|       |   +-- recovery.py
|       |
|       +-- services/
|           |
|           +-- ai_service.py
|           +-- razorpay_service.py
|           +-- recovery_service.py
|
+-- frontend/
|   |
|   +-- index.html
|
+-- requirements.txt
+-- .env.example
+-- .gitignore
+-- README.md
Prerequisites

Before running RecoverIQ, install:

Python 3.11 or later
Git
A Razorpay Test Mode account
A Google Gemini API key
ngrok if public webhook testing is required

Check Python:

python --version

Check Git:

git --version
Installation
1. Clone the Repository
git clone https://github.com/YOUR_USERNAME/RecoverIQ.git

Move into the project directory:

cd RecoverIQ
2. Create a Virtual Environment
python -m venv venv
3. Activate the Virtual Environment

Windows PowerShell:

.\venv\Scripts\Activate.ps1

After activation, you should see something similar to:

(venv) PS C:\Users\...\RecoverIQ>
4. Install Dependencies
pip install -r requirements.txt
Environment Configuration

Create the following file:

backend/.env

Add:

RAZORPAY_KEY_ID=your_razorpay_test_key_id
RAZORPAY_KEY_SECRET=your_razorpay_test_key_secret
RAZORPAY_WEBHOOK_SECRET=your_razorpay_webhook_secret
GOOGLE_API_KEY=your_google_gemini_api_key

Replace the placeholder values with your actual credentials.

Do not commit the .env file to GitHub.

Environment Variables
Variable	Description
RAZORPAY_KEY_ID	Razorpay Test Mode API key
RAZORPAY_KEY_SECRET	Razorpay Test Mode API secret
RAZORPAY_WEBHOOK_SECRET	Secret used for webhook signature verification
GOOGLE_API_KEY	Google Gemini API key
Running the Application

Open PowerShell in the project directory.

Navigate to the backend:

cd backend

Activate the virtual environment if it is not already active:

..\venv\Scripts\Activate.ps1

Start the FastAPI server:

python -m uvicorn app.main:app --reload

You should see:

Application startup complete.

The backend will run at:

http://127.0.0.1:8000
Opening the Dashboard

Open your browser and visit:

http://127.0.0.1:8000/dashboard

The frontend is served directly by FastAPI.

A separate frontend development server is not required for the current implementation.

FastAPI Documentation

FastAPI automatically provides interactive API documentation.

Open:

http://127.0.0.1:8000/docs

This opens Swagger UI.

The OpenAPI specification is available at:

http://127.0.0.1:8000/openapi.json
API Documentation
Health Check
GET /health

Example response:

{
  "status": "healthy"
}
Root Endpoint
GET /

Returns basic application information.

Create Razorpay Order
POST /orders

Example request:

{
  "amount": 50000,
  "currency": "INR"
}

Razorpay expects the amount in paise.

For example:

50000 paise = ₹500
Razorpay Webhook
POST /webhooks/razorpay

Receives Razorpay webhook events.

The main recovery workflow processes:

payment.failed
Get Recovery Cases
GET /recovery-cases

Returns all recovery cases.

Get Recovery Case
GET /recovery-cases/{case_id}

Returns details for a specific recovery case.

Retry Payment
POST /recovery-cases/{case_id}/retry

Starts the payment retry workflow for a recovery case.

Send Customer Message
POST /recovery-cases/{case_id}/message

Triggers the customer recovery message workflow.

Mark Case as Recovered
POST /recovery-cases/{case_id}/recover

Marks a recovery case as recovered.

Dashboard Statistics
GET /dashboard/stats

Returns dashboard metrics including:

Total Failed Payments
Revenue At Risk
High Priority Cases
Estimated Recoverable
Open Cases
Recovered Cases
Razorpay Configuration

RecoverIQ uses Razorpay Test Mode for development and demonstration.

Configure your Razorpay credentials in:

backend/.env

Example:

RAZORPAY_KEY_ID=rzp_test_xxxxxxxxx
RAZORPAY_KEY_SECRET=xxxxxxxxxxxxxxxx

Use Test Mode credentials while developing.

Do not expose production credentials in source code.

Webhook Configuration

A local FastAPI server cannot directly receive webhook requests from Razorpay.

ngrok can expose the local FastAPI server through a public HTTPS URL.

Start FastAPI first:

python -m uvicorn app.main:app --reload

Then open another PowerShell window and run:

ngrok http 8000

ngrok will provide a public URL similar to:

https://example.ngrok-free.dev

Your Razorpay webhook endpoint becomes:

https://example.ngrok-free.dev/webhooks/razorpay

Configure this endpoint in Razorpay.

Enable the following event:

payment.failed
Testing
1. Start FastAPI
cd backend
python -m uvicorn app.main:app --reload
2. Start ngrok

In another terminal:

ngrok http 8000
3. Open Dashboard

Open:

http://127.0.0.1:8000/dashboard

Or use the public ngrok URL:

https://YOUR-NGROK-URL.ngrok-free.dev/dashboard
4. Create a Test Payment

Use the payment interface provided by RecoverIQ.

The backend creates a Razorpay Test Mode order.

5. Trigger a Failed Payment

Use a Razorpay Test Mode failure scenario.

Razorpay should generate:

payment.failed
6. Verify the Webhook

The backend terminal should display:

RAZORPAY WEBHOOK RECEIVED

Then:

AI RECOVERY ANALYSIS

Then:

RECOVERY CASE CREATED
7. Verify the Dashboard

Refresh the dashboard.

The new recovery case should appear.

The dashboard statistics should also update.

Expected Demo Flow
Create Payment
       |
       v
Razorpay Test Payment
       |
       v
Payment Failure
       |
       v
Razorpay Webhook
       |
       v
Signature Verification
       |
       v
Duplicate Check
       |
       v
AI Analysis
       |
       v
Recovery Case
       |
       v
Dashboard
       |
       +--------------------+
       |                    |
       v                    v
Retry Payment        Send Message
       |
       v
Mark Recovered
Recovery Case Management

Each recovery case contains payment and recovery information.

A recovery case can contain:

Case ID
Payment ID
Order ID
Amount
Currency
Payment Method
Failure Code
Failure Reason
Failure Description
Failure Type
Diagnosis
Recovery Probability
Priority
Recommended Action
Retry After
Recovery Strategy
Customer Message
Status
Created At
Recovered At
Recovery Status

Recovery cases can have statuses such as:

open
recovered

open means the payment still requires recovery action.

recovered means the case has been marked as successfully recovered.

Database

RecoverIQ currently uses SQLite.

The database file is:

recoveriq.db

SQLAlchemy is used as the ORM.

The primary recovery model is:

RecoveryCase

The database stores payment failure information and recovery analysis.

The database file should not be committed to GitHub.

Duplicate Webhook Protection

Payment gateways can retry webhook delivery.

This means the same payment event can potentially be received more than once.

RecoverIQ checks the payment ID before performing AI analysis.

Webhook Received
       |
       v
Check Payment ID
       |
       v
Already Processed?
      / \
    YES  NO
     |    |
     v    v
  Skip   AI Analysis
  AI        |
     |      v
     |   Create Case
     |      |
     +------+
        |
        v
      Finish

This prevents:

Duplicate recovery cases
Repeated AI processing
Unnecessary AI API usage
Security

Sensitive credentials are stored using environment variables.

The following values must never be committed to GitHub:

RAZORPAY_KEY_SECRET
RAZORPAY_WEBHOOK_SECRET
GOOGLE_API_KEY

The following files should also remain local:

.env
recoveriq.db

The repository should contain:

.env.example

instead of the real .env.

Troubleshooting
FastAPI Does Not Start

Activate the virtual environment:

.\venv\Scripts\Activate.ps1

Install dependencies:

pip install -r requirements.txt

Start the application:

python -m uvicorn app.main:app --reload
Frontend Does Not Load

Make sure this file exists:

frontend/index.html

Then open:

http://127.0.0.1:8000/dashboard
Razorpay Webhook Returns 404

Make sure FastAPI is running on port 8000.

Run:

ngrok http 8000

Configure Razorpay with:

https://YOUR-NGROK-URL.ngrok-free.dev/webhooks/razorpay
Webhook Signature Verification Fails

Verify that:

RAZORPAY_WEBHOOK_SECRET=...

matches the webhook secret configured in Razorpay.

Gemini Analysis Fails

Verify that:

GOOGLE_API_KEY=...

exists in:

backend/.env

If Gemini is unavailable, the rule-based fallback analysis can be used.

Port 8000 Is Already in Use

Use another port:

python -m uvicorn app.main:app --reload --port 8001

Then start ngrok using the same port:

ngrok http 8001
GitHub Setup

Before pushing the project to GitHub, make sure .gitignore contains:

.env
.env.*
venv/
.venv/
__pycache__/
*.pyc
*.db
*.sqlite
*.sqlite3
.vscode/
.idea/
*.log
Check Git Status

From the project root:

git status

Make sure the following are NOT listed:

.env
recoveriq.db
venv/
Initialize Git

If Git has not been initialized:

git init
Add Files
git add .

Check what will be committed:

git status
Create Commit
git commit -m "Initial RecoverIQ implementation"
Create GitHub Repository

Create a new repository on GitHub.

Recommended repository name:

RecoverIQ

If you already have a local README, do not create another README during GitHub repository initialization.

Connect Local Repository to GitHub

Replace YOUR_USERNAME with your GitHub username:

git remote add origin https://github.com/YOUR_USERNAME/RecoverIQ.git

Verify:

git remote -v
Push the Project

Rename the branch to main:

git branch -M main

Push:

git push -u origin main

After the push completes, refresh the GitHub repository.

Recommended GitHub Repository Structure

The final repository should look similar to:

RecoverIQ/
|
+-- backend/
|   |
|   +-- app/
|       |
|       +-- main.py
|       +-- database.py
|       +-- config.py
|       |
|       +-- models/
|       |   +-- recovery.py
|       |
|       +-- services/
|           +-- ai_service.py
|           +-- razorpay_service.py
|           +-- recovery_service.py
|
+-- frontend/
|   +-- index.html
|
+-- .env.example
+-- .gitignore
+-- README.md
+-- requirements.txt

The repository should NOT contain:

.env
recoveriq.db
venv/
Future Improvements

Potential future improvements include:

PostgreSQL for production database storage
Redis caching
Background task processing
Automated payment retry scheduling
Email notifications
SMS notifications
WhatsApp notifications
Customer-specific recovery strategies
Historical payment analytics
Machine-learning-based recovery prediction
Authentication and authorization
Role-based dashboard access
Production deployment
Monitoring and logging
Automated recovery campaigns
Recovery performance analytics
Project Objective

The objective of RecoverIQ is to reduce revenue loss caused by failed payments by automatically identifying payment failures, analyzing their causes, estimating recovery potential, and providing actionable recovery workflows.

The platform aims to transform failed payment events into structured recovery opportunities.

Author

Your Name

GitHub:

https://github.com/YOUR_USERNAME

License

This project is intended for educational, portfolio, and demonstration purposes.


### Before you push

Change only these two placeholders at the bottom:

```text
Your Name
YOUR_USERNAME

Then save the file as:

README.md

at:

C:\Users\Tanish Agarwal\OneDrive\Desktop\recoveriq\README.md

After that, run:

git status