# Gemini Rolling API Proxy

A rolling proxy server designed to distribute requests across multiple Gemini API keys, preventing `429 Too Many Requests` (Rate Limit) errors and ensuring high availability through intelligent key rotation and automatic retries.

## QuickStart

### 1. Configuration
Create a `config` directory and add the following files:

**`config/keys.json`**
Define your API keys and metadata.
```json
[
  {
    "key": "YOUR_GEMINI_API_KEY_1",
    "name": "Primary-Key",
    "usage_count": 0,
    "reset_on": null
  },
  {
    "key": "YOUR_GEMINI_API_KEY_2",
    "name": "Backup-Key",
    "usage_count": 0,
    "reset_on": null
  }
]
```

**`config/config.json`**
Set the maximum number of retry attempts.
```json
{
  "max_retries": 3
}
```

**`PROXY_TOKEN`**
Set a secure token for proxy authentication in your `.env` file or as an environment variable.
```env
PROXY_TOKEN=your_secure_proxy_token_here
```

### 2. Running the Server

#### Local Execution
```bash
uv run python -m app.main
```

#### Docker Compose
```bash
docker-compose up -d
```

### 3. Usage
Replace the Google Gemini API Base URL with your proxy server address.

- **Base URL**: `http://localhost:8000`
- **Authentication**: Pass your `PROXY_TOKEN` in the `key` query parameter or `x-goog-api-key` header.

**Example Request:**
```bash
curl -X POST "http://localhost:8000/v1beta/models/gemini-1.5-flash:generateContent?key=your_secure_proxy_token_here" \
    -H "Content-Type: application/json" \
    -d '{"contents": [{"parts": [{"text": "Hello!"}]}]}'
```
