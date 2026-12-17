from imports import *
from constants import *


def get_doc_text(doc):
    doc.seek(0)
    pages = []
    for number, page in enumerate(PdfReader(doc).pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append(f"Page {number}\n{text}")
    return "\n\n".join(pages)


@st.cache_resource(show_spinner=False)
def get_text_splitter():
    return RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        length_function=len
    )


def index_pdf(doc):
    try:
        text = get_doc_text(doc)
    except Exception:
        st.warning("Couldn’t read this PDF. Check that it opens without a password.")
        return []
    if not text:
        st.warning("This PDF has no readable text. Try a PDF with selectable text.")
        return []

    chunks = get_text_splitter().split_text(text)
    metadata = {"file_name": doc.name}
    metadatas = [metadata] * len(chunks)
    store = st.session_state.vectorstore
    if store is None:
        store = FAISS.from_texts(chunks, OpenAIEmbeddings(), metadatas=metadatas)
        st.session_state.vectorstore = store
        return list(store.index_to_docstore_id.values())
    return store.add_texts(chunks, metadatas=metadatas)


def handle_documents(docs):
    # Streamlit keeps file IDs across reruns. Never parse a large PDF again for each chat turn.
    indexed = st.session_state.document_dict
    active = {doc.file_id: doc for doc in docs[:MAX_NUM_DOCUMENTS]}
    for file_id in indexed.keys() - active.keys():
        ids = indexed.pop(file_id)
        if ids:
            st.session_state.vectorstore.delete(ids)
    if not any(indexed.values()):
        st.session_state.vectorstore = None

    for file_id, doc in active.items():
        if file_id not in indexed:
            with st.spinner("Processing PDF"):
                try:
                    indexed[file_id] = index_pdf(doc)
                except RuntimeError as error:
                    st.error(str(error))
                    indexed[file_id] = []


def docs_uploader(container):
    if st.session_state.first_file_uploaded:
        container = st.sidebar

    docs = container.file_uploader('Add your Duckuments here!', accept_multiple_files=True,
                                   label_visibility="collapsed", type=ACCEPTED_DOCUMENT_TYPES)
    if docs and not st.session_state.first_file_uploaded:
        st.session_state.first_file_uploaded = True
        st.rerun()

    if len(docs) > MAX_NUM_DOCUMENTS:
        st.warning(f"Only the first {MAX_NUM_DOCUMENTS} PDFs are included.")
    st.session_state.docs = docs
    handle_documents(docs)
