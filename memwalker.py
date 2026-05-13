import os

import openai

from dotenv import load_dotenv
from modules.file_handling import get_text_splitter


from transformers import pipeline


summarizer = pipeline("summarization", model="facebook/bart-large-cnn")



load_dotenv()

openai.api_key = os.getenv("OPENAI_API_KEY")



def summarize(chunk):
    return summarizer(chunk, max_length=200, min_length=30, do_sample=False)



# Memory tree nodes
class Node:
    def __init__(self, summary):
        self.summary = summary
        self.children = []

    def add_child(self, node):
        self.children.append(node)


# Construct memory tree
def build_tree(text):
    # Split text into chunks

    text_splitter = get_text_splitter()

    chunks = text_splitter.split_text(text)

    # Initialize leaf nodes
    leaf_nodes = [Node(summarize(chunk)) for chunk in chunks]

    # Iteratively build tree by summarizing children
    root = summarize_nodes(leaf_nodes)
    return root


# Summarize and merge child nodes
def summarize_nodes(nodes):
    summaries = [node.summary for node in nodes]

    # Summarize children summaries
    summary = summarize(summaries)

    # Create parent node
    parent = Node(summary)

    for node in nodes:
        parent.add_child(node)

    return parent

def build_prompt(question, context, child_summaries):

    prompt = f"""  
    Given the question:
    {question}
    
    Context:
    {context}
    
    Summaries:
    """

    for i, summary in enumerate(child_summaries):
        prompt += f"{i+1}. {summary}\n"

    prompt += """
    If The context is enough to answer the question, your choice shoud be "answer".
    If the shown context and summaries are not relevant, your choice should be "revert".
    Please choose the summary number that is most relevant to answering the question.
    Provide a relevant 1-2 sentence reason explaining your choice. Divide the reason and choice with "####" token like this:
    
    Reason:
    ####  
    
    (your reason)
    ####
    Choice: 
    ####
    (your choice)
    
    """
    return prompt


def parse_action(response):
    choice = response.split("####")[-1]
    reason = response.split("####")[-3]

    print("reason:", reason)
    print("choice:", choice)



    try:
        choice = int(choice)
    except ValueError:
        print("Invalid action")
        return None

    return choice - 1

# Navigation
def navigate(root, question):
    context = ""  # Start with empty context

    # Initialize OpenAI API


    while True:

        # Get child summaries
        child_summaries = [c.summary for c in root.children]

        # Concatenate current context
        context += "\n" + root.summary + "\n"

        # Ask model to pick next step
        prompt = build_prompt(question, context, child_summaries)
        response = openai.Completion.create(engine="gpt-3.5-turbo", prompt=prompt)#, max_tokens=100)

        # Extract chosen action
        action = parse_action(response)

        if action == "revert":
            # Go back up the tree
            root = root.parent
            continue
        elif action == "answer":
            # Exit navigation loop
            break
        else:
            # Descend into chosen child
            root = root.children[action]

    return response


def build_final_prompt(question, context):

  prompt = f"""
Given the question:
{question}

Context:
{context}

What is the answer to the question given the context above?

Answer:
"""

  return prompt

context = '''Joey moved to a new city last year. He found a nice apartment on Cherry Street. The apartment is close to restaurants and parks. Joey likes living on Cherry Street.'''
question = '''Where does Joey live?'''


# Generate response from final context
final_prompt = build_final_prompt(question, context)
final_response = openai.Completion.create(engine="gpt-3.5-turbo", prompt=final_prompt, max_tokens=100)

print(final_response)