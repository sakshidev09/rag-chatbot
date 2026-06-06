import streamlit as st
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
from ollama import chat
import faiss
import numpy as np

# -----------------------------------
# Page Config
# -----------------------------------
st.set_page_config(
    page_title="Local RAG Chatbot",
    page_icon="📄"
)

# -----------------------------------
# Load Embedding Model
# -----------------------------------
@st.cache_resource
def load_model():
    return SentenceTransformer("all-MiniLM-L6-v2")

model = load_model()

# -----------------------------------
# Chunking Function
# -----------------------------------
def chunk_text(text, chunk_size=500):
    chunks = []

    for i in range(0, len(text), chunk_size):
        chunks.append(text[i:i + chunk_size])

    return chunks

# -----------------------------------
# UI
# -----------------------------------
st.title("📄 Local RAG Chatbot")
st.write("Upload a PDF and ask questions about it.")

uploaded_file = st.file_uploader(
    "Upload PDF",
    type="pdf"
)

# -----------------------------------
# Process PDF
# -----------------------------------
if uploaded_file:

    reader = PdfReader(uploaded_file)

    text = ""

    for page in reader.pages:
        page_text = page.extract_text()

        if page_text:
            text += page_text

    chunks = chunk_text(text)

    st.success(f"PDF Loaded Successfully ✅")
    st.write(f"Total Chunks: {len(chunks)}")

    # -----------------------------------
    # Embeddings
    # -----------------------------------
    embeddings = model.encode(chunks)

    # -----------------------------------
    # FAISS Index
    # -----------------------------------
    dimension = embeddings.shape[1]

    index = faiss.IndexFlatL2(dimension)

    index.add(
        np.array(embeddings).astype("float32")
    )

    # -----------------------------------
    # Chat Input
    # -----------------------------------
    question = st.chat_input(
        "Ask a question about the PDF..."
    )

    if question:

        with st.chat_message("user"):
            st.write(question)

        # -----------------------------------
        # Query Embedding
        # -----------------------------------
        query_embedding = model.encode([question])

        distances, indices = index.search(
            np.array(query_embedding).astype("float32"),
            3
        )

        # -----------------------------------
        # Context Retrieval
        # -----------------------------------
        context = ""

        for idx in indices[0]:
            context += chunks[idx] + "\n\n"

        # -----------------------------------
        # Prompt
        # -----------------------------------
        prompt = f"""
You are a helpful PDF assistant.

Use ONLY the information present in the context.

If the answer is not available in the context, reply:

"I could not find that information in the uploaded document."

Context:
{context}

Question:
{question}
"""

        # -----------------------------------
        # Ollama Call
        # -----------------------------------
        with st.spinner("Thinking..."):

            response = chat(
                model="llama3",
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )

            answer = response["message"]["content"]

        # -----------------------------------
        # Display Answer
        # -----------------------------------
        with st.chat_message("assistant"):
            st.write(answer)

        # -----------------------------------
        # Retrieved Chunks
        # -----------------------------------
        with st.expander("View Retrieved Context"):
            st.write(context)