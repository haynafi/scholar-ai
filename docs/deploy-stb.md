# Deploy the backend on a set-top box (Armbian + Cloudflare Tunnel)

For a 1–2 GB ARM box. It runs the API only; summaries come from Gemini, and the frontend stays on Vercel.

## 0. Requirements
- 64-bit Armbian (`uname -m` prints `aarch64`). 32-bit images are not supported by this guide.
- The box connected by cable, reachable over SSH.
- A Gemini API key, and access to the Cloudflare account that holds `jagodev.com`.

## 1. Install
```bash
sudo apt update && sudo apt install -y git python3-venv curl
sudo useradd --system --create-home --home-dir /opt/scholar-ai scholar
sudo -u scholar git clone https://github.com/haynafi/scholar-ai.git /opt/scholar-ai/app
cd /opt/scholar-ai/app
sudo -u scholar python3 -m venv .venv
sudo -u scholar .venv/bin/pip install --only-binary=:all: -r requirements.txt
```

## 2. Configure
```bash
sudo -u scholar cp .env.example .env
sudo -u scholar nano .env
sudo chmod 600 .env
```
Set `APP_ENV=production`, `LLM_PROVIDER=gemini`, `GEMINI_API_KEY`, `CORS_ORIGINS=https://scholar-ai.jagodev.com`, and `SCOPUS_API_KEY` / `OPENALEX_EMAIL` if you use them. Never commit `.env`.

## 3. Run as a service
Create `/etc/systemd/system/scholar-ai.service`:
```ini
[Unit]
Description=ScholarAI API
After=network-online.target
Wants=network-online.target

[Service]
User=scholar
WorkingDirectory=/opt/scholar-ai/app
ExecStart=/opt/scholar-ai/app/.venv/bin/uvicorn main:app --host 127.0.0.1 --port 9999
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```
```bash
sudo systemctl daemon-reload && sudo systemctl enable --now scholar-ai
curl http://127.0.0.1:9999/health
```
`ai_provider` should be `gemini`.

## 4. Tunnel
```bash
curl -LO https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-arm64.deb
sudo dpkg -i cloudflared-linux-arm64.deb
cloudflared tunnel login
cloudflared tunnel create scholar-ai-stb
cloudflared tunnel route dns --overwrite-dns scholar-ai-stb api-scholar-ai.jagodev.com
sudo mkdir -p /etc/cloudflared
sudo cp ~/.cloudflared/<TUNNEL-ID>.json /etc/cloudflared/
```
Create `/etc/cloudflared/config.yml`:
```yaml
tunnel: <TUNNEL-ID>
credentials-file: /etc/cloudflared/<TUNNEL-ID>.json
ingress:
  - hostname: api-scholar-ai.jagodev.com
    service: http://127.0.0.1:9999
  - service: http_status:404
```
```bash
sudo cloudflared service install
curl https://api-scholar-ai.jagodev.com/health
```

## Update later
```bash
cd /opt/scholar-ai/app
sudo -u scholar git pull
sudo -u scholar .venv/bin/pip install --only-binary=:all: -r requirements.txt
sudo systemctl restart scholar-ai
```
