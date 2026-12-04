# hello_api.py: the smallest useful FastAPI app (Appendix E, Listing E.1).
# Two GET endpoints: one with a query parameter, one with a path parameter.
# Prerequisite: pip install -r "Appendix-Code/E-fastapi/requirements.txt"
# Run from the repository root:
#   uvicorn hello_api:app --app-dir "Appendix-Code/E-fastapi" --reload
# Then open http://127.0.0.1:8000/docs, or try:
#   curl "http://127.0.0.1:8000/hello?name=Amira"
#   curl "http://127.0.0.1:8000/convert/25"

from fastapi import FastAPI

app = FastAPI(title="Hello API")


@app.get("/hello")
def hello(name: str = "reader"):
    # name is not in the URL path, so FastAPI reads it from the query string: ?name=Amira
    return {"message": f"Hello, {name}!"}


@app.get("/convert/{celsius}")
def convert(celsius: float, decimals: int = 1):
    # celsius is in the path, so it comes from the URL; decimals is a query parameter.
    # FastAPI turns the text "25" into the float 25.0 because of the type hint.
    fahrenheit = round(celsius * 9 / 5 + 32, decimals)
    return {"celsius": celsius, "fahrenheit": fahrenheit}
