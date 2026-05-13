Designing a chatbot to interact with PDF documents and deliver specific information, summaries, or features of documents can be quite complex, but it’s an interesting problem! Here's a high-level solution, comprising database storage, information retrieval, and interaction through a chatbot:

### 1. Information Extraction:

First, extract and preprocess the data from the PDFs.

- **Text Extraction**: Use a PDF parsing library like PyPDF2 or pdfplumber in Python to extract the text from PDF documents.
- **Entity Recognition**: Use Named Entity Recognition (NER) to identify and tag entities like names, dates, locations, etc.
- **Topic Modeling**: Employ Natural Language Processing (NLP) techniques, like LDA (Latent Dirichlet Allocation), to find the topics discussed in the documents.
- **Summary Extraction**: Utilize automatic text summarization techniques to generate summaries of the documents or specific sections.

### 2. Database Structure:

Store the extracted information in a way that’s easy to query.

- **Document Store**: Use a document-based NoSQL database like MongoDB or Elasticsearch due to their capabilities in storing unstructured data and making it queryable. 
  - Store extracted text, entities, summaries, and other metadata for each PDF.
  - Make use of indexing capabilities to ensure quick retrieval of data.
  
### 3. Information Retrieval:

Develop algorithms and use AI models to retrieve information from the database.

- **Query Understanding**: Utilize NLP to understand user queries, recognizing intents and extracting entities.
- **Search Algorithm**: Implement a search algorithm to fetch relevant data from the database. Consider a combination of exact matching, fuzzy matching, and keyword-based searching.
- **ML Model**: Optionally, employ a machine learning model trained on a relevant corpus to enhance the ability to find relevant information based on the user’s query.

### 4. Chatbot Development:

Implement the chatbot interface and integrate the information retrieval system.

- **User Interface**: Design a user-friendly UI that allows users to ask questions in natural language.
- **Integration**: Integrate the chatbot with the backend database and information retrieval system, ensuring a smooth and rapid interaction.
- **Conversational AI**: Use a conversational AI like Rasa, Google's Dialogflow, or Microsoft’s Bot Framework for natural interaction.
- **Multi-Turn Conversation**: Ensure the bot can manage context in multi-turn conversations, remembering the user’s previous queries to maintain context.
  
### 5. Summarization and Specific Retrieval:

Implement functionality to deliver summaries and specific data.

- **Adaptive Summarization**: Allow the bot to provide summaries of varying lengths based on user requirements.
- **Section Retrieval**: Enable the chatbot to retrieve specific sections or features (like figures, tables, or topics) based on user requests.
  
### 6. User Feedback and Continuous Improvement:

Incorporate mechanisms for user feedback and continuously improve the system.

- **Feedback Loop**: Allow users to provide feedback on the chatbot’s responses to improve accuracy and relevance.
- **Continuous Training**: Periodically retrain the ML models with new data and user feedback to enhance performance.

### Final Note:

While this solution provides a comprehensive approach, remember that developing such a system can be complex and time-consuming. Starting with a Minimum Viable Product (MVP) that focuses on a subset of these features can be a pragmatic way to begin, gradually enhancing capabilities based on user feedback and needs.