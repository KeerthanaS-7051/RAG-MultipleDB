import os
import requests
import json
import pandas as pd
import xml.etree.ElementTree as ET

TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY")

# Load keyword mapping once at start
KEYWORDS_XLSX = "table_keywords.xlsx"
XML_FOLDER = "xml_schemas"

def load_table_keywords():
    try:
        df = pd.read_excel(KEYWORDS_XLSX)
        return df.to_dict(orient="records")
    except Exception as e:
        print(f"Error loading table_keywords.xlsx: {e}")
        return []

def load_table_schema(table_name: str) -> str:
    #Read XML schema for a table
    path = os.path.join(XML_FOLDER, f"{table_name}.xml")
    if not os.path.exists(path):
        return ""
    try:
        tree = ET.parse(path)
        root = tree.getroot()
        schema_text = f"Table {root.attrib['table']}:\n"
        for col in root.findall("column"):
            schema_text += f"- {col.attrib['name']} ({col.attrib['type']}): {col.attrib['description']}\n"
        return schema_text
    except Exception as e:
        return f"Error loading schema for {table_name}: {e}"

TABLE_KEYWORDS = load_table_keywords()

def identify_tables(user_question: str) -> list:
    relevant_tables = set()
    for mapping in TABLE_KEYWORDS:
        keyword = mapping.get("Keyword", "").lower()
        table = mapping.get("Table", "").lower()
        if keyword and keyword in user_question.lower():
            relevant_tables.add(table)
    return list(relevant_tables)

def llama_generate_sql(user_question: str, memory: list) -> str:
    try:
        # Identify relevant tables
        tables = identify_tables(user_question)
        schemas = "\n\n".join([load_table_schema(t) for t in tables]) if tables else "No specific schema context."

        prompt = f"""
You are a SQL expert for the Chinook music database.

The Chinook database has the following main tables:
- Artist(ArtistId, Name)
- Album(AlbumId, Title, ArtistId)
- Track(TrackId, Name, AlbumId, MediaTypeId, GenreId, Composer, Milliseconds, Bytes, UnitPrice)
- Genre(GenreId, Name)
- MediaType(MediaTypeId, Name)
- Playlist(PlaylistId, Name)
- PlaylistTrack(PlaylistId, TrackId)
- Customer(CustomerId, FirstName, LastName, Country, Email)
- Invoice(InvoiceId, CustomerId, InvoiceDate, BillingCountry, Total)
- InvoiceLine(InvoiceLineId, InvoiceId, TrackId, UnitPrice, Quantity)
- Employee(EmployeeId, LastName, FirstName, Title, ReportsTo, HireDate, City, Country)

Use the following recent conversation for context:
{json.dumps(memory[-3:], indent=2) if memory else "No prior context."}

Task:
- Convert the user's question into a valid SQL SELECT query.
- Use JOINs when needed.
- Only output the SQL query, nothing else.
- Ensure the query is safe (no UPDATE, DELETE, INSERT, DROP).
- Example formats:
    SELECT Name FROM Artist;
    SELECT Title FROM Album WHERE ArtistId = 5;
    SELECT g.Name, COUNT(*) FROM Track t
      JOIN Genre g ON t.GenreId = g.GenreId
      GROUP BY g.Name;

User question: {user_question}
"""
        response = requests.post(
            "https://api.together.xyz/v1/chat/completions",
            headers={"Authorization": f"Bearer {TOGETHER_API_KEY}"},
            json={
                "model": "meta-llama/Meta-Llama-3-70B-Instruct-Turbo",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 300,
            },
            timeout=30,
        )

        if response.status_code == 200:
            data = response.json()
            sql_query = data["choices"][0]["message"]["content"].strip()
            sql_query = sql_query.split("```sql")[-1].split("```")[0].strip()
            return sql_query

        return "SELECT * FROM customers;"  # fallback query

    except Exception as e:
        return f"SELECT * FROM customers; -- fallback due to error: {e}"

def llama_rephrase(user_question: str, sql_result: dict, memory: list) -> str:
    try:
        prompt = f"""
You are a helpful assistant answering questions about the Chinook music database.

Question: {user_question}
SQL Result: {json.dumps(sql_result, indent=2)}

Conversation so far:
{json.dumps(memory[-3:], indent=2) if memory else "No prior context."}

Please provide the answer as a clear table in Markdown format if the result has rows and columns.
If there are too many rows, summarize the first 10.
"""
        
        response = requests.post(
            "https://api.together.xyz/v1/chat/completions",
            headers={"Authorization": f"Bearer {TOGETHER_API_KEY}"},
            json={
                "model": "meta-llama/Meta-Llama-3-70B-Instruct-Turbo",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 300,
            },
            timeout=30,
        )

        if response.status_code == 200:
            data = response.json()
            return data["choices"][0]["message"]["content"].strip()

        return "Sorry, I couldn’t generate a response."
    except Exception as e:
        return f"Error during rephrasing: {e}"
