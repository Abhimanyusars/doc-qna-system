from langchain_core.documents import Document
from langchain_core.language_models import BaseChatModel
from langchain_core.prompts import ChatPromptTemplate

MULTI_QUERY_PROMPT = ChatPromptTemplate.from_template(
    """You are an AI assistant helping improve document search.
Generate {count} alternative search queries that capture different phrasings
and aspects of the user's question. Each query should be on its own line.
Do not number the lines. Do not add explanations.

Original question: {question}

Alternative queries:"""
)


def generate_query_variants(question: str, llm: BaseChatModel, count: int) -> list[str]:
    prompt = MULTI_QUERY_PROMPT.format_messages(question=question, count=count)
    response = llm.invoke(prompt)
    content = response.content if hasattr(response, "content") else str(response)

    variants = [line.strip() for line in content.strip().split("\n") if line.strip()]
    # Always include the original question
    all_queries = [question] + [q for q in variants if q.lower() != question.lower()]
    return all_queries[: count + 1]


def multi_query_retrieve(
    queries: list[str],
    retriever,
    top_k: int,
) -> list[Document]:
    seen: set[str] = set()
    results: list[Document] = []

    for query in queries:
        docs = retriever.invoke(query)
        for doc in docs:
            key = doc.page_content[:200]
            if key not in seen:
                seen.add(key)
                results.append(doc)

    return results[:top_k]
