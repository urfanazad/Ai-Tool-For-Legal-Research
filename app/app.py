from flask import Flask, render_template, request, jsonify
import os
import re
from sentence_transformers import SentenceTransformer, util
import torch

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
MODEL = SentenceTransformer('all-MiniLM-L6-v2')
DOC_EMBEDDINGS = MODEL.encode([doc['content'] for doc in DOCUMENTS], convert_to_tensor=True)

def search_documents(query, mode='keyword'):
    if not query:
        return []

    if mode == 'semantic':
        query_embedding = MODEL.encode(query, convert_to_tensor=True)
        cos_scores = util.pytorch_cos_sim(query_embedding, DOC_EMBEDDINGS)[0]
        k = min(5, len(DOCUMENTS))
        top_results = torch.topk(cos_scores, k=k)

        results = []
        for score, idx in zip(top_results[0], top_results[1]):
            doc = DOCUMENTS[idx]
            summary_content = ' '.join(doc["content"].splitlines()[1:])
            # Highlighting is more complex for semantic, so we'll just show a summary
            summary = summary_content[:250] + "..."
            results.append({"title": doc["title"], "summary": summary})
        return results

    # --- Keyword Search Logic ---
    phrases = re.findall(r'"([^"]*)"', query)
    negative_keywords = re.findall(r'NOT\s+(\w+)', query, re.IGNORECASE)
    clean_query = re.sub(r'"[^"]*"', '', query)
    clean_query = re.sub(r'NOT\s+\w+', '', clean_query, flags=re.IGNORECASE)
    keywords = clean_query.lower().split()

    results = []
    for doc in DOCUMENTS:
        content_lower = doc["content"].lower()

        if any(re.search(r'\b{}\b'.format(re.escape(word)), content_lower, re.IGNORECASE) for word in negative_keywords):
            continue
        if not all(phrase.lower() in content_lower for phrase in phrases):
            continue
        if not all(re.search(r'\b{}\b'.format(re.escape(word)), content_lower, re.IGNORECASE) for word in keywords):
            continue

        summary_content = ' '.join(doc["content"].splitlines()[1:])
        all_terms_to_highlight = keywords + phrases

        first_match_pos = -1
        for term in all_terms_to_highlight:
            match = re.search(re.escape(term), summary_content, re.IGNORECASE)
            if match:
                pos = match.start()
                if first_match_pos == -1 or pos < first_match_pos:
                    first_match_pos = pos

        if first_match_pos == -1: first_match_pos = 0

        snippet_start = max(0, first_match_pos - 80)
        snippet = summary_content[snippet_start : snippet_start + 250]

        highlighted_snippet = snippet
        for term in all_terms_to_highlight:
            highlighted_snippet = re.sub(
                r'({})'.format(re.escape(term)),
                r'<strong>\1</strong>',
                highlighted_snippet,
                flags=re.IGNORECASE
            )

        if snippet_start > 0: highlighted_snippet = "..." + highlighted_snippet
        if (snippet_start + 250) < len(summary_content): highlighted_snippet = highlighted_snippet + "..."

        results.append({"title": doc["title"], "summary": highlighted_snippet})

    return results

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/search', methods=['POST'])
def search():
    data = request.get_json()
    query = data.get('query')
    mode = data.get('mode', 'keyword')

    results = search_documents(query, mode)

    return jsonify(results)

if __name__ == '__main__':
    app.run(debug=True)