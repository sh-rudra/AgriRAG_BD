from __future__ import annotations

import json

import streamlit as st

from src.config import get_settings
from src.limits import check_query
from src.rag_chain import RAGChain

st.set_page_config(page_title="AgriRAG-BD", page_icon="🌾", layout="centered")
st.markdown(
    """<style>
    .block-container {max-width: 920px; padding-top: 2rem}
    .confidence {border:1px solid #ccd4ce; border-radius:1rem; padding:.18rem .65rem;
                 font-size:.82rem; display:inline-block}
    [data-testid="stChatMessage"] {border:1px solid #e1e5e2; border-radius:.5rem}
    </style>""",
    unsafe_allow_html=True,
)

settings = get_settings()


@st.cache_resource(show_spinner="Loading agricultural knowledge index…")
def load_chain() -> RAGChain:
    return RAGChain(settings)


def corpus_manifest() -> dict:
    path = settings.index_dir / "manifest.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


with st.sidebar:
    st.header("Search settings")
    crop_label = st.selectbox("Crop filter", ["Auto", "Rice", "Potato", "Soil", "All"])
    top_k = st.slider("Retrieved passages", 2, 8, settings.top_k)
    st.divider()
    st.caption(f"LLM: {settings.llm_provider} / {settings.llm_model}")
    st.caption(f"Embeddings: {settings.embedding_model.rsplit('/', 1)[-1]}")
    manifest = corpus_manifest()
    if manifest:
        st.caption(f"Corpus: {manifest['documents']} documents · {manifest['chunks']} passages")
        st.caption("Languages: " + ", ".join(f"{k.upper()} {v}" for k, v in manifest["languages"].items()))

st.title("AgriRAG-BD")
st.caption("Citation-grounded rice, potato and soil guidance in বাংলা and English")

if not settings.api_key:
    st.info(f"Add {settings.llm_provider.upper()}_API_KEY to use answer generation. Retrieval and abstention remain testable.")

sample_prompts = [
    "ধানের ব্লাস্ট রোগের লক্ষণ ও দমন পদ্ধতি কী?",
    "আলুর নাবি ধসা রোগের অনুকূল আবহাওয়া কী?",
    "লবণাক্ত মাটিতে ধান চাষের প্রধান সীমাবদ্ধতা কী?",
    "How should harvested potatoes be cured and stored?",
    "What weather favours potato late blight?",
    "Who won the football World Cup?",
]

st.write("Try a sample question:")
columns = st.columns(3)
chosen = None
for index, prompt in enumerate(sample_prompts):
    if columns[index % 3].button(prompt, key=f"sample-{index}", use_container_width=True):
        chosen = prompt

if "messages" not in st.session_state:
    st.session_state.messages = []
if "query_count" not in st.session_state:
    st.session_state.query_count = 0

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("result"):
            result = message["result"]
            st.markdown(f'<span class="confidence">{result["confidence"]} confidence</span>', unsafe_allow_html=True)
            st.caption(
                f"Retrieval {result['latency']['retrieval_ms']:.0f} ms · "
                f"Generation {result['latency']['generation_ms']:.0f} ms · "
                f"Total {result['latency']['total_ms']:.0f} ms"
            )
            if result.get("error"):
                st.warning(result["error"])
            if result["citations"]:
                with st.expander("Sources"):
                    for source in result["citations"]:
                        st.markdown(f"**[{source['id']}] [{source['title']}]({source['url']}) — page {source['page']}**")
                        st.caption(source["snippet"])

query = chosen or st.chat_input("Ask an agricultural question / কৃষি বিষয়ে প্রশ্ন করুন")
if query:
    allowed, reason = check_query(query, st.session_state.query_count, settings)
    st.session_state.messages.append({"role": "user", "content": query})
    if not allowed:
        answer = {"role": "assistant", "content": reason}
    else:
        st.session_state.query_count += 1
        crop = None if crop_label == "Auto" else crop_label.lower()
        try:
            with st.spinner("Searching the extension documents…"):
                result = load_chain().ask(query, crop=crop, top_k=top_k)
            answer = {"role": "assistant", "content": result.answer, "result": result.__dict__}
        except Exception as exc:
            answer = {"role": "assistant", "content": "The knowledge index could not be loaded.", "result": {
                "confidence": "Low", "latency": {"retrieval_ms": 0, "generation_ms": 0, "total_ms": 0},
                "citations": [], "error": str(exc), "abstained": False, "scores": []}}
    st.session_state.messages.append(answer)
    st.rerun()

