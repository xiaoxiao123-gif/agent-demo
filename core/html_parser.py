from bs4 import BeautifulSoup
import re
def parse_html(html: str):
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(["script", "style"]):
        tag.decompose()

    title = soup.title.string if soup.title else ""
    text = soup.get_text(separator=" ")

    # ⭐ 关键：清洗换行 & 多空格
    text = re.sub(r"\s+", " ", text)

    return title.strip(), text.strip()