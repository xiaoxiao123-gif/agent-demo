from fastapi import APIRouter
from v2.service import semantic_search_v2_ai
from v1.service import doc_store as v1_doc_store  # ⭐复用数据
from v2.service import build_vectors

router = APIRouter(prefix="/v2")


initialized = False

from fastapi.responses import FileResponse

@router.get("")
def v2_home():
    return FileResponse("app/static/v2.html")

@router.get("/search")
def search(q: str):


    results = semantic_search_v2_ai(q)
    print(type(results))
    print(results)
    response = []


    for item in results:
        # 直接使用 item 里的内容，或者按需重新组装
        response.append({
            "id": item["id"],
            "title": item["title"],
            "snippet": item["snippet"],
            "score": item["score"]
        })

    return {
        "query": q,
        "results": response
    }

