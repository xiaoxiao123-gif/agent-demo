import json
from fastapi import APIRouter
from starlette.responses import FileResponse

from v3.service import ask_oncall_stream

router = APIRouter(prefix="/v3")


from fastapi.responses import StreamingResponse

import json

import json

@router.get("/stream")
def chat_stream(q: str):

    def event_generator():
        try:
            for text in ask_oncall_stream(q):
                print("👉 send:", text)

                yield f"data: {json.dumps({
                    'type': 'token',
                    'content': text
                })}\n\n"

        except Exception as e:
            print("💥 error:", e)

            yield f"data: {json.dumps({
                'type': 'error',
                'content': str(e)
            })}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )
@router.get("")
def v3_home():
    return FileResponse("app/static/v3.html")