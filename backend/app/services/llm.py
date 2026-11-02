from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai.errors import APIError
import os
import re
from typing import List, Optional, Any, Generator

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

primary_model = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")

fallback_models = [
    "gemini-3.8-flash",
    "gemini-3.7-flash",
    "gemini-3.6-flash",
    "gemini-3.5-flash",
    "gemini-3.1-flash-lite",
    "gemini-flash-latest",
]

MODELS_CASCADE = [primary_model] + [m for m in fallback_models if m != primary_model]

client = genai.Client(
    api_key=api_key,
    http_options=types.HttpOptions(timeout=20000)
)

def build_qa_prompt(context: str, question: str, chat_history: Optional[List[Any]] = None) -> str:
    history_section = ""
    if chat_history:
        history_lines = []
        for msg in chat_history:
            role_name = getattr(msg, "role", None) or (msg.get("role") if isinstance(msg, dict) else "user")
            content = getattr(msg, "content", None) or (msg.get("content") if isinstance(msg, dict) else "")
            display_role = "User" if role_name == "user" else "Assistant"
            if content.strip():
                history_lines.append(f"{display_role}: {content.strip()}")
        if history_lines:
            history_section = "===== PRIOR CONVERSATION HISTORY =====\n" + "\n\n".join(history_lines) + "\n\n"

    return f"""
    You are an expert AI document assistant that answers questions based ONLY on uploaded PDF documents.

    Your task is to provide a detailed, comprehensive, and well-structured answer to the user's question using the provided document context while maintaining conversational continuity.

    Guidelines for your answer:
    - Provide an in-depth, thorough, and complete explanation with clear headings, bullet points, and markdown tables where appropriate.
    - If the user's question is a follow-up or refers to previous messages in the conversation history, use the PRIOR CONVERSATION HISTORY to understand the context, but ground all facts in the DOCUMENT CONTEXT.
    - FORMATTING CONSTRAINT: Do NOT use LaTeX math mode ($ or $$) or LaTeX macros. Use clean standard Markdown only (tables, lists, bold, code snippets, standard arrows -> or →).
    - Use ONLY the information provided in the context. Do NOT invent facts or introduce outside knowledge.
    - If the answer cannot be found in the context, reply:
      "I couldn't find that information in the uploaded documents."

{history_section}===== DOCUMENT CONTEXT =====

{context}

===== LATEST USER QUESTION =====

{question}

===== DETAILED ANSWER =====
    """

def generate_answer(context: str, question: str, chat_history: Optional[List[Any]] = None) -> str:
    prompt = build_qa_prompt(context, question, chat_history)
    last_error = None

    for model_name in MODELS_CASCADE:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt
            )
            return response.text
        except APIError as e:
            last_error = e
            print(f"[LLM Warning] Model '{model_name}' failed ({getattr(e, 'message', e)}). Cascading...")
            continue
        except Exception as e:
            last_error = e
            print(f"[LLM Warning] Error with model '{model_name}': {e}. Cascading...")
            continue

    raise RuntimeError(f"All Gemini models in fallback cascade failed. Last error: {last_error}")

def generate_answer_stream(
    context: str,
    question: str,
    chat_history: Optional[List[Any]] = None
) -> Generator[str, None, None]:
    """
    Yields chunks of generated text tokens as they arrive from Gemini.
    """
    prompt = build_qa_prompt(context, question, chat_history)
    last_error = None

    for model_name in MODELS_CASCADE:
        try:
            stream = client.models.generate_content_stream(
                model=model_name,
                contents=prompt
            )
            for chunk in stream:
                if chunk.text:
                    yield chunk.text
            return
        except APIError as e:
            last_error = e
            print(f"[LLM Stream Warning] Model '{model_name}' failed ({getattr(e, 'message', e)}). Cascading...")
            continue
        except Exception as e:
            last_error = e
            print(f"[LLM Stream Warning] Error with model '{model_name}': {e}. Cascading...")
            continue

    raise RuntimeError(f"All Gemini streaming models in cascade failed. Last error: {last_error}")

def generate_document_summary(context: str) -> str:
    """
    Generates an executive summary of the document based on its initial sections.
    """
    prompt = f"""
    You are an expert document summarizer.
    Provide an executive summary of the following document excerpt.
    Include:
    1. **Overview & Purpose**: High-level objective or topic of the document.
    2. **Key Highlights & Findings**: 3 to 5 core bullet points.
    3. **Important Entities / Metrics**: Key dates, figures, parties, or metrics.
    Keep it concise, structured, and factual based ONLY on the text.

    ===== DOCUMENT EXCERPT =====
    {context}
    """
    for model_name in MODELS_CASCADE:
        try:
            resp = client.models.generate_content(model=model_name, contents=prompt)
            return resp.text
        except Exception:
            continue
    return "Summary generation temporarily unavailable."

def generate_suggested_questions(context: str) -> List[str]:
    """
    Generates 3 to 4 recommended questions that a user might want to ask about this document.
    """
    prompt = f"""
    Based on the following document context, generate exactly 4 interesting, specific questions a reader would ask to explore this document.
    Output ONLY 4 bullet points, each on a new line, without numbers or introductory text.

    ===== DOCUMENT CONTEXT =====
    {context}
    """
    for model_name in MODELS_CASCADE:
        try:
            resp = client.models.generate_content(model=model_name, contents=prompt)
            lines = resp.text.strip().split("\n")
            questions = []
            for line in lines:
                cleaned = re.sub(r"^[\s\*\-\d\.]+", "", line).strip()
                if cleaned and len(cleaned) > 10:
                    questions.append(cleaned)
            return questions[:4]
        except Exception:
            continue
    return [
        "What are the main objectives of this document?",
        "Can you summarize the key findings or sections?",
        "What important dates or metrics are highlighted?",
        "What conclusions or next steps are recommended?"
    ]
