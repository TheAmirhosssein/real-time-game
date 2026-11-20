import uvicorn

from core_duel.settings import API_HOST, API_PORT

if __name__ == "__main__":
    uvicorn.run("core_duel.server.app:app", host=API_HOST, port=API_PORT, reload=False)
