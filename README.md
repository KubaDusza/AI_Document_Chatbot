

## Serverless version (December 2026)

Live demo: https://jakubdusza.com/demos/ducky/

The Streamlit app below runs in the browser; `serverless/` makes it work without a server. `serverless/index.html` runs `app.py`, `modules/` and `utils/` in the visitor's browser with [stlite](https://github.com/whitphx/stlite) (Streamlit on Pyodide). `serverless/shims/` stands in for the libraries that can't run there: the OpenAI client, LangChain's FAISS store and text splitter, and the PyTorch emotion model. They call `serverless/handler.py`, an AWS Lambda function that answers in OpenAI's format with Amazon Bedrock (Claude Haiku 4.5 for the answers, Nova Micro for the mood avatar, Titan for the embeddings). Answers stream in browsers with WebAssembly JavaScript Promise Integration (Chrome, Edge); elsewhere they appear at once. `serverless/streamlit_app.py` starts the app and puts back two Streamlit calls the newer Streamlit dropped. A daily cap keeps a public demo from running up a bill. The deployment scripts live in the portfolio repository (`scripts/setup-demos.sh`, `scripts/deploy-preview.sh`).

The demo accepts up to six PDFs of 25 MB each. It extracts selectable text in the browser and sends the chunks to the API for embedding. Each answer shows the top match from the search, with the full passage available for longer excerpts. The model still receives up to two matches. Removing a PDF excludes it from future searches. Clear the chat to remove earlier answers and their excerpts.

# 🦆 Ducky Chatbot 🐤
[duckyai.streamlit.app](https://duckyai.streamlit.app/?access_key=bbe22d09-e2dc-40ce-8617-82421a285b05)
An AI assistant created to be helpful, harmless, and honest. Just like a friendly duck! *quack!*

This chatbot allows users to upload documents and chat with the bot to get information from the documents. The bot will search the uploaded documents and use relevant excerpts to answer your questions.
The information retrieval system relies on chunking the input documents and vectorizing them, to then use similarity search to retrieve relevant chunks. This was very useful with older GPT models, that had ~3000 context window tokens. Right now, for everyday cases it is not needed, only potentially useful for a very large documents or series of documents.


## How it works *quack!*

1. Upload PDF documents using the file uploader button
2. Type a question in the chat interface
3. The bot will search the documents and try to find the best answer
4. You can also ask it general questions

## What can it do?
- Take in multiple PDFs
- Answer general and detailed questions to the best of its duck abilities.
- Provide context and excerpts from uploaded documents
- your emoji will be based on the emotion of the message!

## Technologies used
This chatbot is built using:

- Streamlit for the web interface
- Langchain for NLP features:
    - text splitting
    - embedding
    - vectorizing, etc.
- Transformers and Huggingface API for the emoji emotion display
- OpenAI API for embeddings and the LLM

## TODOs
- Add OCR support
- Support additional file formats like docx, txt, csv, xslx etc
- Add multiprocessing when vectorizing document text
- Save user messages and session state per user
- Improve information extraction/retrieval

## Installation
you can use it on [duckyai.streamlit.app](https://duckyai.streamlit.app/?access_key=bbe22d09-e2dc-40ce-8617-82421a285b05) or host it by yourself! it's so easy!

1. Clone the repo
2. Create a virtualenv and activate:
    - on MacOS/Linux:
        python3 -m venv myenv && source myenv/bin/activate
    - on Windows:
        python -m venv myenv && myenv\Scripts\activate
 
4. Install dependencies: pip install -r requirements.txt
5. Create a credentials file in the .streamlit directory and add OpenAI API key
6. change the REMOVE_RESTRICTIONS flag in the constants.py to True
7. Run the app: streamlit run app.py

So come on and give it a quack! The friendliest chatbot around won't quack you up but will do its best to help out. 🦆🐤
