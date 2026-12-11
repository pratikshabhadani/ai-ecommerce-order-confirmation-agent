# Order Confirmation Voice Agent — backend starter

Backend: FastAPI + SQLite. Bolna handles the call and speech. The backend owns order data and status changes.

## Included
- 10 sample orders (`ORD1001`–`ORD1010`)
- Unique phone number per order
- Lookup endpoint
- Confirm/cancel endpoints
- E.164 phone normalization
- Bearer-token authentication for all order endpoints
- Conditional `pending`-only updates
- Audit table for status changes
- Hindi agent prompt and Bolna function-tool field-mapping reference

## 1. Run locally (Windows PowerShell)

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set `BOLNA_FUNCTION_TOKEN` to a long random secret. Keep it private.

## 2. Set your test phone number

Open `seed_db.py`. Replace `TEST_PHONE_NUMBER` with the exact number you will enter in Bolna's **Get a call from agent** screen, in international format, e.g. `+91XXXXXXXXXX`.

Do not share your phone number in this project chat. Put it only in your local file.

Then run:

```powershell
python seed_db.py
```

The first order (ORD1001) is assigned to your test number. The other nine are sample data.

## 3. Start the backend

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Check `http://127.0.0.1:8000/health`.

The Bolna cloud cannot call localhost. Before connecting Bolna, deploy this API to a public HTTPS host or use a secure HTTPS tunnel for development. Do not expose the database file.

## 4. Configure Bolna HTTP function tools

Read `bolna_tools_reference.json`. Create three HTTP function tools in Bolna:
- `get_order_by_phone` → `POST /api/orders/lookup`
- `confirm_order` → `POST /api/orders/confirm`
- `cancel_order` → `POST /api/orders/cancel`

All three need header:
`Authorization: Bearer <same BOLNA_FUNCTION_TOKEN>`

**Important:** The JSON file deliberately marks the recipient-number mapping as a placeholder. In Bolna's tool editor, map it to the actual recipient number variable available in your account's live-call context. Do not hardcode your number in the agent prompt. Verify the exact variable name in the dashboard/API config before saving. The backend rejects missing/invalid phone numbers.

The update tools must send both `order_id` and the same call recipient phone number. This prevents an order ID alone from being sufficient to change a record.

## 5. Agent prompt

Use `bolna_agent_prompt_hi.txt` as the system prompt. Set the welcome message in Hindi. Suggested speech configuration from Bolna's official current skill:
- Hindi STT: Deepgram `nova-3`, language `multi-hi`
- Hindi TTS: Sarvam, model `bulbul-v2`, voice `meera`
- LLM example: OpenAI `gpt-4.1-mini`
- Telephony input/output: use the provider already configured for your Bolna account

Provider and voice availability may depend on your Bolna account and configured credentials. Confirm availability in the dashboard before choosing.

## 6. API contract

All order endpoints require `Authorization: Bearer <token>`.

### Lookup
`POST /api/orders/lookup`
```json
{"phone_number":"+91XXXXXXXXXX"}
```

Returns order details only to the authenticated function tool. The agent must not speak them until identity is verified.

### Confirm
`POST /api/orders/confirm`
```json
{"order_id":"ORD1001","phone_number":"+91XXXXXXXXXX"}
```

### Cancel
`POST /api/orders/cancel`
```json
{"order_id":"ORD1001","phone_number":"+91XXXXXXXXXX"}
```

Only `pending` can transition to `confirmed` or `cancelled`. Repeating the same action returns `already_in_requested_state`; attempting the opposite action after a completed update returns `conflict`.

## 7. Current limitation / integration gate

The Bolna custom tool configuration must pass the current call's recipient phone number to `phone_number`. The dashboard may expose it through a built-in call variable or through call/user data. Confirm the exact supported variable mapping in your Bolna function-tool editor. The project intentionally does not guess that variable name.

Also confirm that the "Get a call from agent" flow in your workspace executes custom function tools during live calls. A successful live call test should show the tool execution and its HTTP response in Bolna logs.

## 8. Safety
- Never put Bolna API keys in the system prompt.
- Never reveal order details before confirming the person is the named customer.
- Do not call confirm/cancel on vague speech.
- Do not claim success until the tool returns success.
- Cancelled rows are retained.
