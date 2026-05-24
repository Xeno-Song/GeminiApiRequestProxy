import httpx
import logging
import re
import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import Request, Response
from fastapi.responses import StreamingResponse
from app.core.key_manager import key_manager
from app.core.config import settings

logger = logging.getLogger("uvicorn.error")
GOOGLE_API_BASE_URL = "https://generativelanguage.googleapis.com"

def extract_retry_delay(body: bytes) -> Optional[int]:
    """
    Extracts the retry delay (in seconds) from the response body.
    """
    if not body:
        return None

    text = body.decode("utf-8", errors="ignore")
    
    try:
        match = re.search(r'\{"@type":"type\.googleapis\.com/google\.rpc\.RetryInfo".*?\}', text)
        if match:
            data = json.loads(match.group())
            delay_str = data.get("retryDelay", "")
            if delay_str.endswith("s"):
                return int(float(delay_str[:-1]))
    except (json.JSONDecodeError, ValueError):
        pass

    match = re.search(r'Please retry in ([\d.]+)s', text)
    if match:
        try:
            return int(float(match.group(1)))
        except ValueError:
            pass

    return None

async def proxy_handler(request: Request, path: str, client: httpx.AsyncClient):
    req_id = str(uuid.uuid4())[:8]
    max_retries = settings.get_max_retries()
    last_response = None
    
    # Extract model name from the path
    model_match = re.search(r'/models/([^:/?#]+)', path)
    model_name = model_match.group(1) if model_match else "unknown_model"
    
    for attempt in range(1, max_retries + 1):
        selected_key_obj = key_manager.get_available_key(model_name)
        
        if not selected_key_obj:
            logger.error(f"[{req_id}] [Attempt {attempt}] [Key None] No available API keys left for model: {model_name}")
            break

        key_index = key_manager.keys.index(selected_key_obj)
        key_name = selected_key_obj.name
        selected_key = selected_key_obj.key
        
        logger.info(f"[{req_id}] [Attempt {attempt}] [Key {key_index}:{key_name}] Requesting: {path} (Model: {model_name})")

        url = f"{GOOGLE_API_BASE_URL}/{path}"
        params = dict(request.query_params)
        params["key"] = selected_key
        
        headers = dict(request.headers)
        headers.pop("host", None)
        headers["x-goog-api-key"] = selected_key
        
        body = await request.body()

        try:
            rp_req = client.build_request(
                method=request.method,
                url=url,
                params=params,
                headers=headers,
                content=body
            )
            rp_resp = await client.send(rp_req, stream=True)

            if rp_resp.status_code == 429:
                resp_body = await rp_resp.aread()
                delay = extract_retry_delay(resp_body)
                
                if delay:
                    reset_at = datetime.now(timezone.utc) + timedelta(seconds=delay)
                    logger.warning(f"[{req_id}] [Attempt {attempt}] [Key {key_index}:{key_name}] {model_name} Limited. Retry after {delay}s. Reset at: {reset_at}")
                else:
                    now = datetime.now(timezone.utc)
                    reset_at = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
                    logger.warning(f"[{req_id}] [Attempt {attempt}] [Key {key_index}:{key_name}] {model_name} Limited. No delay info, reset at midnight UTC.")
                
                key_manager.mark_as_limited(selected_key, model_name, reset_at)
                await rp_resp.aclose()
                
                last_response = (rp_resp.status_code, resp_body, dict(rp_resp.headers), key_index)
                continue

            if 500 <= rp_resp.status_code < 600:
                resp_body = await rp_resp.aread()
                logger.warning(f"[{req_id}] [Attempt {attempt}] [Key {key_index}:{key_name}] Server Error ({rp_resp.status_code}) for {model_name}. Retrying with different key...")
                await rp_resp.aclose()
                
                last_response = (rp_resp.status_code, resp_body, dict(rp_resp.headers), key_index)
                continue

            key_manager.increment_usage(selected_key)
            logger.info(f"[{req_id}] [Attempt {attempt}] [Key {key_index}:{key_name}] Result: {rp_resp.status_code}")

            resp_headers = dict(rp_resp.headers)
            resp_headers["X-Proxy-Key-Index"] = str(key_index)
            # Remove Content-Encoding and Content-Length as aiter_bytes() decompresses the content
            resp_headers.pop("Content-Encoding", None)
            resp_headers.pop("Content-Length", None)

            return StreamingResponse(
                rp_resp.aiter_bytes(),
                status_code=rp_resp.status_code,
                headers=resp_headers
            )

        except Exception as e:
            logger.exception(f"[{req_id}] [Attempt {attempt}] [Key {key_index}:{key_name}] Proxy Exception: {str(e)}")
            err_headers = {"X-Proxy-Key-Index": str(key_index)}
            return Response(content=f"Proxy Error: {str(e)}", status_code=502, headers=err_headers)

    if last_response:
        status, body, headers, key_index = last_response
        final_headers = dict(headers)
        final_headers["X-Proxy-Key-Index"] = str(key_index)
        return Response(content=body, status_code=status, headers=final_headers)
    
    return Response(
        content="All retry attempts exhausted or no keys configured.", 
        status_code=429, 
        headers={"X-Proxy-Key-Index": "None"}
    )
