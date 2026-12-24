# Deploying the OpsFlo web demo to Vercel

The repository applications are Python CLIs. This deployment adds a browser
interface on Vercel while keeping Ollama inference, SQLite, and ChromaDB on
your Windows PC. Vercel cannot connect to `localhost` on your PC, so a secure
Cloudflare Tunnel connects the Vercel API proxy to a small local gateway.

The PC, Ollama, three local API processes, and tunnel must stay online. A
Cloudflare Quick Tunnel URL is temporary; stopping/restarting the tunnel
changes the URL. For a stable public service, use a named tunnel and a domain
you control, or move the backend to an always-on host.

## Prerequisites

- Python 3.10 or newer and Node.js/npm
- Ollama running locally with `llama3.2:3b` and `nomic-embed-text`
- Vercel CLI authenticated with the account that owns the deployment
- `cloudflared` installed

Install Cloudflare Tunnel on Windows if needed:

```powershell
winget install --id Cloudflare.cloudflared --exact
```

## Configure the local backend

Run these commands from the combined repository root:

```powershell
python -m pip install -r requirements.txt
Copy-Item .env.example .env
$token = python -c "import secrets; print(secrets.token_urlsafe(32))"
notepad .env
```

Set `OPSFLO_API_TOKEN` in `.env` to the generated token. Do not commit `.env`
or share the token in chat. Keep the Ollama values pointed at your local
server. Confirm both models are downloaded:

```powershell
ollama list
```

Run the web-deployment unit tests before starting services:

```powershell
python -m pytest tests -v
```

Start the local APIs and authenticated gateway:

```powershell
.\deployment\start-local-backend.ps1
```

The script starts the Task 1 API, Task 4 API, and gateway on loopback ports
8111, 8112, and 8110. Task 4 startup embeds the knowledge-base documents and
persists its Chroma collection locally.

In a separate PowerShell window, start a temporary tunnel:

```powershell
cloudflared tunnel --protocol http2 --url http://127.0.0.1:8110
```

Keep this command running. Copy the `https://...trycloudflare.com` URL printed
by Cloudflare; it is the backend URL for the next step. HTTP/2 avoids relying
on QUIC/UDP connectivity.

## Configure and deploy the Vercel web app

The Vercel project root must be `deployment/vercel-app`. This keeps the
serverless function dependencies separate from local ChromaDB/model packages.
From that project directory, create or link the Vercel project:

```powershell
Set-Location deployment\vercel-app
vercel link
```

Add these two Production environment variables using the Vercel CLI prompts or
the project’s **Settings → Environment Variables** page:

- `OPSFLO_BACKEND_URL`: the Cloudflare HTTPS tunnel URL, without a trailing slash
- `OPSFLO_API_TOKEN`: the same token stored in the local `.env`

Do not put the token in the browser, HTML, Git, or a command-line argument.
Redeploy after setting the variables:

```powershell
vercel --prod
```

Open the resulting `https://<project>.vercel.app` URL. The status indicator
should show the backend online. Submit a complaint or ask a knowledge-base
question to verify end-to-end behavior.

When using GitHub integration, set the Vercel project’s **Root Directory** to
`deployment/vercel-app` so deployments use the same small dependency set.

To stop the local services, run from the repository root:

```powershell
.\deployment\stop-local-backend.ps1
```

## Troubleshooting both task routes

Task 1 and Task 4 share the Vercel proxy and local gateway. If both fail, first
open `https://<project>.vercel.app/api/health`. The gateway must be reachable
on `127.0.0.1:8110`, with the workers on ports `8111` and `8112`. Start the
services from the repository root with:

```powershell
.\deployment\start-local-backend.ps1
```

Keep both the backend services and the tunnel running. If a Quick Tunnel is
restarted, Cloudflare issues a different URL: update the Vercel Production
`OPSFLO_BACKEND_URL` to that HTTPS URL and redeploy with `vercel --prod`.
Never set the deployed backend URL to `localhost`; that would refer to Vercel,
not your PC. Non-JSON upstream errors report the upstream HTTP status and
content type to help distinguish gateway/tunnel failures from application
responses.

## Security and operational limits

- The Vercel function keeps `OPSFLO_API_TOKEN` server-side and authenticates to
  the local gateway. Local worker APIs bind only to `127.0.0.1`.
- The gateway limits AI requests to 30 per minute and rejects unauthenticated
  requests.
- The public web interface does not require user sign-in. Anyone with its URL
  can submit requests, subject to the gateway limit.
- A Quick Tunnel is for testing, not production; its URL and availability are
  temporary. The PC must remain awake and connected.
- SQLite and ChromaDB data persist on the PC, not on Vercel.
- The generated answer can still be wrong. Follow site safety procedures and
  use qualified human review for safety-critical decisions.
