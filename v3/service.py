
import os
import re
from typing import List

from langchain_core.tools import tool
from langchain.agents import create_agent
from langchain_deepseek import ChatDeepSeek
from bs4 import BeautifulSoup
from v2.service import  get_ai_search_plan

llm = ChatDeepSeek(
    model="deepseek-chat",
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    temperature=0.2
)


def extract_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")


    for tag in soup(["script", "style"]):
        tag.decompose()

    text = soup.get_text(separator="\n")

    return text

@tool
def readFile(fname: str) -> str:
        """读取 data 目录下的 SOP HTML 文件，输入文件名如 sop-001.html，返回清洗后的正文内容"""
        if fname not in fname:
            return f"❌ 禁止访问: {fname}"

        path = os.path.join("data", fname)
        with open(path, "r", encoding="utf-8") as f:
            html = f.read()

        clean_text = extract_text(html)

        return clean_text[:2000]


from v1.service import doc_store
def clean_text(s: str):

    s = s.replace("\\n", " ")


    s = s.replace("\n", " ")


    s = re.sub(r"\s+", " ", s)

    return s
def retrieve_candidates(query: str, top_k: int = 5):
    plan = get_ai_search_plan(query, doc_store)

    suggested_ids = plan.get("suggested_ids", [])


    valid_ids = [
        doc_id for doc_id in suggested_ids
        if doc_id in doc_store
    ]


    final_ids = valid_ids[:top_k]
    print(final_ids)
    print("this is ids")
    return [doc_id + ".html" for doc_id in final_ids]
system_prompt = """
你是一个 On-Call 运维助手。

你只能使用 readFile 工具读取 SOP 文件。

【强制规则】：
1. 只能从 candidates 列表中选择文件
2. 严禁读取不在 candidates 内的文件
3. 如果 candidates 不够，请说明“信息不足”，不要乱读
4. 每次调用 readFile 前必须确认文件在 candidates 中
5. 优先选择最相关的1-2个文件，不要全部读取

违规行为：
- 读取未提供的文件
- 猜测文件名
- 一次性读取所有文件

可用文件：
{candidates}
"""

def build_agent():
    agent = create_agent(
        model=llm,
        tools=[readFile],
        system_prompt=system_prompt
    )
    return agent

def ask_oncall_stream(query: str):
    candidates = retrieve_candidates(query)
    agent = build_agent()

    user_input = f"""
可选 SOP 文件：
{candidates}

用户问题：
{query}
"""

    stream = agent.stream({
        "messages": [
            {"role": "user", "content": user_input}
        ]
    })

    for chunk in stream:
        try:
            print("🔥 chunk:", chunk)


            yield clean_text(str(chunk))

        except Exception as e:
            yield f"[ERROR] {str(e)}"