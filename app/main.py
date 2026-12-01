from fastapi import FastAPI

app = FastAPI(title="Ticketing System", version="0.1.0")


@app.get("/")
def root():
    return {"message": "Ticketing System API is running"}


@app.get("/health")
def health_check():
    return {"status": "ok"}