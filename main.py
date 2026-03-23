from fastapi import FastAPI
from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware

from v1.routes import router as v1_router
from v2.routes import router as v2_router
from v3.routes import router as v3_router
from v1.service import add_document
from core.html_parser import parse_html
from v1.service import doc_store
from v2.service import build_vectors
import os

from fastapi.staticfiles import StaticFiles

def load_data():
    print("📦 开始加载本地文档...")

    for filename in os.listdir("data"):
        if not filename.endswith(".html"):
            continue

        path = os.path.join("data", filename)

        with open(path, "r", encoding="utf-8") as f:
            html = f.read()
            doc_id = filename.replace(".html", "")

            title, text = parse_html(html)
            add_document(doc_id, title, text)

    print("✅ 文档加载完成")






@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🚀 启动中...")

    # ✅ 1. 加载文档（V1）
    load_data()
    print(f"📄 文档数: {len(doc_store)}")

    # ✅ 2. 构建向量（V2）
    build_vectors(doc_store)
    print("🧠 向量构建完成")

    print("✅ 系统就绪")
    yield

    print("🛑 服务关闭")


app = FastAPI(lifespan=lifespan)

app.include_router(v1_router)
app.include_router(v2_router)
app = FastAPI(lifespan=lifespan)

# 跨域
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(v1_router)
app.include_router(v2_router)

app.include_router(v3_router)
#uvicorn main:app --reload

from fastapi.responses import FileResponse
@app.get("/")
def home():
    return FileResponse("app/static/dashboard.html")

app.mount("/static", StaticFiles(directory="app/static"), name="static")