from flask import Flask, render_template, request, jsonify
import os

app = Flask(__name__)

def search_documents(query):
    documents = []
    doc_dir = 'app/legal_documents'
    for filename in os.listdir(doc_dir):
        if filename.endswith(".txt"):
            with open(os.path.join(doc_dir, filename), 'r') as f:
                content = f.read()
                if query.lower() in content.lower():
                    title = content.splitlines()[0].replace("Case Title: ", "")
                    documents.append({"title": title, "summary": content})
    return documents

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