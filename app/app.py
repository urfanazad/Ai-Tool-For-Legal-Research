from flask import Flask, render_template, request, jsonify
import os

app = Flask(__name__)

# Load documents into memory at startup
def load_documents():
    documents = []
    doc_dir = 'app/legal_documents'
    if not os.path.exists(doc_dir):
        os.makedirs(doc_dir)
    for filename in os.listdir(doc_dir):
        if filename.endswith(".txt"):
            with open(os.path.join(doc_dir, filename), 'r') as f:
                content = f.read()
                title = content.splitlines()[0].replace("Case Title: ", "")
                documents.append({"title": title, "content": content})
    return documents

DOCUMENTS = load_documents()

def search_documents(query):
    if not query:
        return []

    query_words = set(query.lower().split())

    results = []
    for doc in DOCUMENTS:
        doc_words = set(doc["content"].lower().split())
        if query_words.issubset(doc_words):
            summary = ' '.join(doc["content"].splitlines()[1:])[:200] + "..."
            results.append({"title": doc["title"], "summary": summary})

    return results

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/search', methods=['POST'])
def search():
    data = request.get_json()
    query = data.get('query')

    results = search_documents(query)

    return jsonify(results)

if __name__ == '__main__':
    app.run(debug=True)