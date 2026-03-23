import os

from sentence_transformers import SentenceTransformer, CrossEncoder
import numpy as np
from langchain_text_splitters import RecursiveCharacterTextSplitter
from core.tokenizer import tokenize
from v1.service import inverted_index, doc_store


embedding_model = SentenceTransformer("shibing624/text2vec-base-chinese")
rerank_model = CrossEncoder('BAAI/bge-reranker-base', max_length=512)



text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=400,
    chunk_overlap=50,
    separators=["\n\n", "\n", "。", "！", "？", " ", ""]
)



def build_vectors(all_docs: dict):
    global doc_vectors
    doc_vectors = []
    for doc_id, doc in all_docs.items():
        chunks = text_splitter.split_text(doc["text"])

        title_boost = (doc['title'] + " ") * 3
        texts_to_embed = [f"{title_boost}\n内容: {c}" for c in chunks]

        vectors = embedding_model.encode(texts_to_embed)
        for i, vec in enumerate(vectors):
            doc_vectors.append({
                "doc_id": doc_id,
                "vector": vec,
                "text": chunks[i],
                "title": doc["title"]
            })


import numpy as np
from typing import List, Dict
from langchain_deepseek import ChatDeepSeek
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field



key=os.getenv("DEEPSEEK_API_KEY")
# 1. 定义 Agent 的输出结构
class SearchPlan(BaseModel):
    refined_query: str = Field(description="转换后的专业检索词")
    suggested_ids: List[str] = Field(description="预测最相关的 SOP ID 列表")
    reason: str = Field(description="判定理由")



llm = ChatDeepSeek(
    model='deepseek-chat',
    api_key=key,
    temperature=0.1
)
parser = JsonOutputParser(pydantic_object=SearchPlan)


def get_ai_search_plan(query: str, all_docs: dict) -> Dict:


    doc_outline = [{"id": str(k), "title": str(v["title"])} for k, v in all_docs.items()]
    print(doc_outline)
    prompt = ChatPromptTemplate.from_template(
        "你是一个运维专家。现有以下 SOP 文档清单：\n{outline}\n\n"
        "用户输入：'{query}'\n"
        "请分析用户意图，输出最可能的文档 ID 列表，并将口语转化为 3 个专业检索关键词。\n"
        "{format_instructions}"
    )

    chain = prompt | llm | parser
    try:
        return chain.invoke({
            "outline": doc_outline,
            "query": query,
            "format_instructions": parser.get_format_instructions()
        })
    except Exception as e:
        print(f"⚠️ Agent 异常: {e}")
        return {"refined_query": query, "suggested_ids": [], "reason": "降级为原始检索"}


def semantic_search_v2_ai(query: str, top_k=5):

    plan = get_ai_search_plan(query, doc_store)
    refined_q = plan["refined_query"]
    print(f"🤖 AI 建议查询: {refined_q} | 建议ID: {plan['suggested_ids']}")
    print("over")

    query_vec = embedding_model.encode(refined_q)
    doc_best_scores = {}

    for item in doc_vectors:
        doc_id = item["doc_id"]
        sim = np.dot(query_vec, item["vector"]) / (np.linalg.norm(query_vec) * np.linalg.norm(item["vector"]) + 1e-9)


        if doc_id in plan["suggested_ids"]:
            sim += 0.2

        if sim > doc_best_scores.get(doc_id, 0):
            doc_best_scores[doc_id] = float(sim)


    top_20 = sorted(doc_best_scores.items(), key=lambda x: x[1], reverse=True)[:20]
    candidate_ids = [item[0] for item in top_20]


    if not candidate_ids: return []

    pairs = [[refined_q, doc_store[id]['title'] + "\n\n" + doc_store[id]['text'][:700]] for id in candidate_ids]
    rerank_scores = rerank_model.predict(pairs)



    final_results = []
    for i, doc_id in enumerate(candidate_ids):
        rerank_score = float(rerank_scores[i])

        agent_boost = 1.0 if doc_id in plan["suggested_ids"] else 0.0


        score = rerank_score * 0.5 + agent_boost * 0.5



        final_results.append({
            "id": doc_id,
            "title": doc_store[doc_id]["title"],
            "score": score,
            "snippet": doc_store[doc_id]["text"][:150],
            "agent_hint": "AI 强力推荐" if agent_boost else ""
        })

    final_results.sort(key=lambda x: x["score"], reverse=True)
    return final_results[:top_k]
