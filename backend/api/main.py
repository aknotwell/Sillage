from fastapi import FastAPI, Query, Depends
import sqlalchemy as db
import pandas as pd 
from database import get_db

app = FastAPI()

@app.get("/")
def root():
    return {"message": "Hello World"}

@app.get("/api/fragrance/autocomplete")
def autocomplete_fragrance(q: str, conn = Depends(get_db)):
    """
    Returns a list of matching perfumes for a search dropdown.
    Example: /api/perfumesautocomplete?q=dior
    """
    query = db.text("""
    SELECT id, name 
    FROM fra_perfumes
    WHERE name LIKE :search_term 
    ORDER BY rating_count DESC
    LIMIT 10
                    
    """)
    result = conn.execute(query, {"search_term": f"%{q}%"}).fetchall()
    return [{"id": row.id, "name": row.name} for row in result]