# AI-Powered E-commerce Order Confirmation Voice Agent

An AI-powered voice agent that handles e-commerce order confirmation and cancellation through natural phone conversations.

Built using **Bolna, Python, FastAPI, and SQLite**.

## Project Overview

This project automates the order confirmation conversation between an e-commerce business and its customers using an AI voice agent.

The agent communicates with customers in Hindi/Hinglish, verifies their identity, retrieves order details, and processes their confirmation or cancellation through a backend API.

Bolna Voice Agent Link: https://bolna.ai/a/94790598-7e2b-43a4-b3ff-553620b411fd 

## Key Features

- AI-powered voice conversations using Bolna.
- Registered phone number collection and order lookup.
- Customer identity verification before disclosing order details.
- Order confirmation and cancellation.
- FastAPI backend with authenticated endpoints.
- SQLite database for order storage.
- Phone number validation and E.164 normalization.
- Protection against unauthorized or conflicting order updates.
- Order event history for tracking status changes.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend development |
| FastAPI | REST API |
| SQLite | Order database |
| Bolna | AI voice agent |
| Uvicorn | API server |
| Pytest | Backend testing |

## System Architecture

```text
       Customer
          |
          v
    Bolna Voice Agent
          |
          v
      FastAPI Backend
          |
          v
      SQLite Database
          |
          v
   Order Status Updated
```

## How It Works

1. The customer provides their registered phone number.
2. The voice agent retrieves the corresponding order.
3. The agent verifies the customer's identity.
4. After successful verification, it shares the product and price.
5. The customer chooses to confirm or cancel.
6. The agent calls the appropriate backend endpoint.
7. The backend validates the order ID and phone number.
8. SQLite updates the order status.

## Order Statuses

- `pending`
- `confirmed`
- `cancelled`

Only pending orders can transition to confirmed or cancelled.

## API Endpoints

All order endpoints require Bearer token authentication.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/api/orders/lookup` | Find an order by phone number |
| POST | `/api/orders/confirm` | Confirm an order |
| POST | `/api/orders/cancel` | Cancel an order |

## Local Setup

### 1. Clone the repository

```bash
git clone https://github.com/pratikshabhadani/ai-ecommerce-order-confirmation-agent.git
cd ai-ecommerce-order-confirmation-agent
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Set a private value for `BOLNA_FUNCTION_TOKEN` in `.env`.

Never publish `.env` or share the token.

### 5. Initialize sample data

```bash
set -a
source .env
set +a
python seed_db.py
```

### 6. Start the backend

```bash
python -m uvicorn app.main:app --reload --port 8000
```

Health check:

`http://127.0.0.1:8000/health`

## Testing

Run the backend tests:

```bash
python -m pytest -q
```

## Demonstration

The project can be demonstrated through a manually initiated Bolna call while the local FastAPI backend is running and accessible through an HTTPS tunnel.

The demonstration covers:

- Phone number collection.
- Order lookup.
- Customer identity verification.
- Order confirmation or cancellation.
- Database status verification.

## Security

- API endpoints use Bearer token authentication.
- Order updates require both order ID and registered phone number.
- Customer details are not disclosed before identity verification.
- Environment secrets and local database files should not be committed to GitHub.

## Project Status

The backend tests pass, and the manual order confirmation flow has been successfully tested.

**Developed as an AI-powered e-commerce order management project.**
