from fastapi import APIRouter
from pydantic import BaseModel
from starlette.responses import FileResponse

from core.html_parser import parse_html
from v1.service import add_document, search, build_snippet, doc_store

router = APIRouter(prefix="/v1")


class Document(BaseModel):
    id: str
    html: str


@router.post("/documents")
def add_doc(doc: Document):
    title, text = parse_html(doc.html)
    add_document(doc.id, title, text)

    return {
        "id": doc.id,
        "title": title
    }


@router.get("/search")
def search_api(q: str):
    results = search(q)

    response = []

    for doc_id, score in results:
        doc = doc_store.get(doc_id)
        if not doc:
            continue

        snippet = build_snippet(doc["text"], q)

        response.append({
            "id": doc_id,
            "title": doc["title"],
            "snippet": snippet,
            "score": score
        })

    return {
        "query": q,
        "results": response
    }


@router.get("")
def index():
    return FileResponse("app/static/v1.html")