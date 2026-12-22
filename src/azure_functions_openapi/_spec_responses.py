from __future__ import annotations

from typing import Any, get_origin
import warnings

from pydantic import BaseModel

from azure_functions_openapi._schema_version_conversion import _MEDIA_SCHEMA_KEYS
from azure_functions_openapi._spec_build_context import BuildContext
from azure_functions_openapi._spec_operation_resolution import ResolvedOperation
from azure_functions_openapi.utils import hoist_inline_defs, type_to_schema


def resolve_media_schema(raw_schema: Any, context: BuildContext) -> Any:
    if isinstance(raw_schema, type) and issubclass(raw_schema, BaseModel):
        return context.model_to_schema(raw_schema, context.components, mode="serialization")
    if get_origin(raw_schema) is not None:
        return type_to_schema(raw_schema, context.components, mode="serialization")
    return hoist_inline_defs(raw_schema, context.components, hoist_flat=context.hoist_flat_schemas)


def build_responses(
    entry: tuple[str, dict[str, Any]], operation: ResolvedOperation, context: BuildContext
) -> dict[str, Any]:
    func_name, meta = entry
    responses: dict[str, Any] = {}
    for status, detail in meta.get("response", {}).items():
        resp = dict(detail)
        resp.setdefault("description", "")
        resp_content = resp.get("content")
        if isinstance(resp_content, dict):
            hoisted_content: dict[str, Any] = {}
            for media, media_obj in resp_content.items():
                if isinstance(media_obj, dict) and any(
                    key in media_obj for key in _MEDIA_SCHEMA_KEYS
                ):
                    new_media_obj = dict(media_obj)
                    if "itemSchema" in new_media_obj and context.openapi_version != "3.2.0":
                        # Removed before resolution so no orphan component is registered.
                        del new_media_obj["itemSchema"]
                        downgrade_message = (
                            f"Response media type '{media}' for "
                            f"function '{func_name}' uses "
                            f"'itemSchema', which is an OpenAPI 3.2 "
                            f"feature for sequential/streaming media "
                            f"types, but the target openapi_version "
                            f"is {context.openapi_version}. The field was "
                            f"removed from the output. Use "
                            f"openapi_version='3.2.0' for streaming "
                            f"responses."
                        )
                        context.events.downgrade_drops.append(downgrade_message)
                        warnings.warn(
                            downgrade_message, RuntimeWarning, stacklevel=context.warning_stacklevel
                        )
                    for schema_key in _MEDIA_SCHEMA_KEYS:
                        if schema_key in new_media_obj:
                            new_media_obj[schema_key] = resolve_media_schema(
                                new_media_obj[schema_key], context
                            )
                    media_obj = new_media_obj
                hoisted_content[media] = media_obj
            resp["content"] = hoisted_content
        resp_headers = resp.get("headers")
        if isinstance(resp_headers, dict):
            hoisted_headers: dict[str, Any] = {}
            for name, header in resp_headers.items():
                if isinstance(header, dict) and "schema" in header:
                    header = dict(header)
                    header["schema"] = resolve_media_schema(header["schema"], context)
                hoisted_headers[name] = header
            resp["headers"] = hoisted_headers
        responses[str(status)] = resp

    if meta.get("response_model"):
        success = [key for key in responses if key.isdigit() and 200 <= int(key) < 300]
        with_body = [key for key in success if key not in ("204", "205")]
        # 204/205 cannot carry content; when they are the only declared success
        # statuses the model has nowhere to go, so no 200 is invented for it.
        if success and not with_body:
            ensure_default_response(responses)
            return responses
        target_status = with_body[0] if with_body else "200"
        try:
            model_schema = context.model_to_schema(
                meta["response_model"], context.components, mode="serialization"
            )
            if target_status not in responses:
                responses[target_status] = {
                    "description": "Successful Response",
                    "content": {"application/json": {"schema": model_schema}},
                }
            else:
                content = responses[target_status].setdefault("content", {})
                if not isinstance(content, dict):
                    content = {}
                    responses[target_status]["content"] = content
                json_content = content.setdefault("application/json", {})
                if not isinstance(json_content, dict):
                    json_content = {}
                    content["application/json"] = json_content
                json_content.setdefault("schema", model_schema)
        except Exception as error:
            # Arbitrary model hooks can raise any exception; retain the existing
            # strict/substitution policy at this user-supplied schema boundary.
            context.schema_failure(operation, (func_name, f"response {target_status}", error))
    ensure_default_response(responses)
    return responses


def ensure_default_response(
    responses: dict[str, Any], schema: dict[str, Any] | None = None
) -> None:
    if any(status != "default" for status in responses):
        return
    responses["200"] = {
        "description": "Successful Response",
        "content": {
            "application/json": {"schema": schema if schema is not None else {"type": "object"}}
        },
    }
