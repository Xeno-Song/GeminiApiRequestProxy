import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
import httpx
from app.core.config import settings
from app.core.key_manager import key_manager
from app.api.proxy import proxy_handler

# 전역 HTTP 클라이언트 (타임아웃을 None으로 설정하여 스트리밍 끊김 방지)
http_client = httpx.AsyncClient(timeout=None)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 서버 시작 시 키 로드 및 클라이언트 준비
    key_manager.load()
    yield
    # 서버 종료 시 클라이언트 닫기
    await http_client.aclose()

app = FastAPI(title="Gemini Rolling API Proxy", lifespan=lifespan)

@app.middleware("http")
async def token_auth_middleware(request: Request, call_next):
    """
    API Key 위치(쿼리 파라미터 또는 헤더)에 PROXY_TOKEN이 있는지 검증하는 미들웨어.
    """
    # 1. 쿼리 파라미터의 'key' 확인
    provided_token = request.query_params.get("key")
    
    # 2. 헤더의 'x-goog-api-key' 확인 (쿼리 파라미터에 없는 경우)
    if not provided_token:
        provided_token = request.headers.get("x-goog-api-key")
    
    # 3. 설정된 PROXY_TOKEN과 비교
    if not provided_token or provided_token != settings.PROXY_TOKEN:
        return JSONResponse(
            status_code=403, 
            content={"detail": "Invalid or missing Proxy Token. Access denied."}
        )
    
    response = await call_next(request)
    return response

@app.get("/health")
async def health_check():
    available_count = sum(1 for k in key_manager.keys if k.is_available())
    return {
        "status": "ok", 
        "message": "Proxy server is running on localhost.",
        "total_keys": len(key_manager.keys),
        "available_keys": available_count
    }

@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def proxy(request: Request, path: str):
    return await proxy_handler(request, path, http_client)

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=settings.PORT, reload=True)
