from fastapi import FastAPI, Query, Depends
import sqlalchemy as db
import pandas as pd 
app = FastAPI()

@app.get("/")
def root():
    return {"message: " "Hello World"}