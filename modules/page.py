from utils import utils
from constants import *
from imports import *


def sticky_header():
    header = st.container()
    header.header(NAME_OF_THE_SITE + "  " + MAIN_ICON)
    header.write("""<div class='fixed-header'/>""", unsafe_allow_html=True)

    # Custom CSS for the sticky header
    st.markdown(
        """
    <style>
        div[data-testid="stVerticalBlock"] div:has(div.fixed-header) {
            position: sticky;
            background: #0E1117;
            top: 2rem;
            z-index: 999;
        }
        div[data-testid="stChatMessage"] [data-testid="stText"] {
            color: #bfc4ce;
            font-size: 0.875rem;
            overflow-wrap: anywhere;
        }
        .fixed-header {
            border-bottom: 4px solid #262730;
        }
    </style>
        """,
        unsafe_allow_html=True
    )



def display_pdfs():
    if st.session_state.docs:
        for uploaded_file in st.session_state.docs:
            try:
                pages = convert_from_bytes(uploaded_file.read(), fmt="png", dpi=200)
                st.write(f"{len(pages)} page(s) loaded!")

                # Display images
                for i, page in enumerate(pages):
                    bio = io.BytesIO()  # Create a BytesIO object
                    page.save(bio, format="PNG")  # Save image to BytesIO object
                    st.image(bio, caption=f"Page {i + 1}", use_column_width=True)  # Display image
            except Exception as e:
                st.write("Error processing PDF: ", str(e))

def display_relevant_fragments(match):
    if match is None:
        return

    # PDF content and filenames are untrusted. Render both literally, including Markdown.
    title = f"Top match · {match.metadata['file_name']}"
    first_line, _, rest = match.page_content.partition("\n")
    passage = match.page_content
    if first_line.startswith("Page ") and first_line[5:].isdigit() and rest:
        title += f" · {first_line}"
        passage = rest
    st.text(title)
    preview = " ".join(passage.split())
    if len(passage) <= 220:
        st.text(passage)
    else:
        if len(preview) > 220:
            preview = preview[:220].rsplit(" ", 1)[0] + "…"
        st.text(preview)
        with st.expander("Show full passage"):
            st.text(match.page_content)


def clear_regenerate_button_callback():
    st.session_state.messages = []
    st.session_state.display_clear_button = False


def regenerate_callback():
    st.session_state.messages = st.session_state.messages[:-2]
    st.session_state.display_clear_button = False
    st.session_state.regenerate = True


def display_chat_buttons():


    if st.session_state.messages:
        st.session_state.display_clear_button = True


    if st.session_state.display_clear_button:
        button1, button2 = st.columns(2)

        button1.button('clear', use_container_width=True, on_click=clear_regenerate_button_callback)
        button2.button('regenerate', use_container_width=True, on_click=regenerate_callback)
