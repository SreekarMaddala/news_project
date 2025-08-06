from flask import Flask, render_template, request, jsonify
import os
from dotenv import load_dotenv
import requests
import json
from datetime import datetime

load_dotenv()

app = Flask(__name__)

# API Keys
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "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")
GEMINI_API_KEY = "AIzaSyD13VC9lOtrpR9h7oqd4hagBrQJIU5v9UY"

def search_news(query, max_results=10):
    """Search for news articles using Tavily API"""
    url = "https://api.tavily.com/search"
    
    headers = {"Content-Type": "application/json"}
    
    payload = {
        "api_key": TAVILY_API_KEY,
        "query": query,
        "search_depth": "basic",
        "max_results": max_results,
        "include_domains": ["reuters.com", "cnn.com", "bbc.com", "nytimes.com", "washingtonpost.com"],
        "topic": "news"
    }
    
    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        return {"error": str(e)}

def summarize_text(text, max_length=200):
    """Summarize text using Google Gemini API"""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_API_KEY}"
    
    headers = {
        "Content-Type": "application/json"
    }
    
    # Clean the text to ensure it's not too long
    clean_text = text[:2000] if len(text) > 2000 else text
    
    payload = {
        "contents": [{
            "parts": [{
                "text": f"Please provide a concise 2-3 sentence summary of this news article. Focus on the key facts and main points:\n\n{clean_text}"
            }]
        }],
        "generationConfig": {
            "temperature": 0.3,
            "maxOutputTokens": max_length,
            "topP": 0.8,
            "topK": 40
        }
    }
    
    try:
        response = requests.post(url, headers=headers, json=payload)
        if response.status_code == 429:
            return "Summary unavailable due to rate limits. Please try again later."
        response.raise_for_status()
        result = response.json()
        
        if 'candidates' in result and result['candidates']:
            summary = result['candidates'][0]['content']['parts'][0]['text'].strip()
            return summary
        else:
            return "Unable to generate summary at this time."
            
    except (requests.exceptions.RequestException, KeyError, IndexError) as e:
        return f"Error generating summary: {str(e)}"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/search', methods=['POST'])
def search():
    data = request.json
    query = data.get('query', '')
    
    if not query:
        return jsonify({"error": "Please provide a search query"}), 400
    
    search_results = search_news(query, max_results=10)
    
    if "error" in search_results:
        return jsonify({"error": search_results["error"]}), 500
    
    articles = []
    for article in search_results.get('results', []):
        content = article.get('content', article.get('snippet', 'No content available'))
        summary = summarize_text(content)
        articles.append({
            'title': article.get('title', 'No title'),
            'content': content,
            'url': article.get('url', ''),
            'published': article.get('published_date', 'Date not available'),
            'summary': summary
        })
    
    return jsonify({
        'query': query,
        'articles': articles,
        'total_results': len(articles)
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
