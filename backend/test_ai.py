import requests
 
response = requests.post(
    "http://localhost:11434/api/generate",
    json={
        "model": "qwen:4b",
        "prompt": """
        Extract the obligation, responsible party,
        deadline and clause number as JSON.
 
        Clause 4.2:
        All regulated entities must encrypt customer
        data at rest by 31 March 2027.
        """,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0
        }
    },
    timeout=180
)
 
response.raise_for_status()
print(response.json()["response"])