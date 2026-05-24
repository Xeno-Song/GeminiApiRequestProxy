# Plan: Model-Specific Rate Limit Management

## 1. Objective
Currently, the proxy locks an entire API key when any model returns a `429 Too Many Requests` error. Since Gemini API quotas are managed per model, the goal is to implement a granular lock system where a key is only restricted for the specific model that hit the limit, remaining available for other models.

## 2. Technical Changes

### 2.1 Data Model Update (`app/models/key.py`)
- **Change**: Replace `reset_on: Optional[str]` with `model_resets: Dict[str, str]`.
- **Detail**: 
    - Store the reset timestamp as a value and the model name as the key.
    - Example: `{"gemini-1.5-flash": "2026-05-21T15:00:00Z", "gemini-1.5-pro": null}`.

### 2.2 Key Selection Logic Update (`app/core/key_manager.py`)
- **Method Signature Change**: `get_available_key()` $\rightarrow$ `get_available_key(model_name: str)`.
- **Updated Logic**:
    1. Filter keys by checking if the `model_name` in `model_resets` has passed its reset time.
    2. Apply the **Least Used** algorithm among keys available *for that specific model*.
    3. Reset the specific model's usage count (if separate tracking is implemented) or general usage count.

### 2.3 Recovery Logic Update (`app/core/key_manager.py`)
- **Method Signature Change**: `mark_as_limited(key_value, reset_at)` $\rightarrow$ `mark_as_limited(key_value, model_name, reset_at)`.
- **Update**: Only the entry for the specific `model_name` in the `model_resets` dictionary is updated.

### 2.4 Request Path Parsing (`app/api/proxy.py`)
- **Model Extraction**: Extract the model name from the request path.
- **Path Pattern**: `/v1beta/models/{model_name}:generateContent` or `/v1beta/models/{model_name}:streamGenerateContent`.
- **Implementation**: Use regex or string splitting to isolate `{model_name}` and pass it to the `KeyManager`.

## 3. Expected Workflow
1. Client requests `gemini-1.5-flash`.
2. Proxy identifies the model as `gemini-1.5-flash`.
3. `KeyManager` provides a key that is not limited *for flash*.
4. If a `429` occurs:
    - The specific key is marked as limited *only for flash*.
    - The proxy immediately retries with another key available *for flash*.
5. If a subsequent request for `gemini-1.5-pro` comes in, the previously limited key can still be used (if it's not limited for *pro*).

## 4. Success Criteria
- [ ] API keys are not globally locked upon a 429 error.
- [ ] Keys are correctly rotated per-model.
- [ ] Logs clearly indicate which model-key combination is being limited.
