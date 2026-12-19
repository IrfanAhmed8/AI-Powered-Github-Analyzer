import os
import requests
from dotenv import load_dotenv
load_dotenv()
from click import prompt
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, HttpUrl
from service.repo_service import clone_repo
from service.analyzer import directory_traverse
from utils.content_utils import get_imp_file_content
from utils.build_prompt import build_prompt
from service.gemini_service import generate_ai_insights
from utils.polish_response import polish_response,polish_chat_response
from utils.content_utils import get_imp_file_content
from utils.build_chat_prompt import build_chat_prompt
from utils.selected_file_content import selected_file_content
from utils.store_chat_history import store_chat_history
from service.create_chunk import create_file_documents
from fastapi.responses import RedirectResponse
from utils.embed_chunks import embed_chunks
from utils.clean_search_response import clean_chunks
from fastapi.middleware.cors import CORSMiddleware
from utils.save_repo_index import save_repo_index, load_repo_index
from service.qdrant_service import create_collection
from service.qdrant_service import upsert_file_documents
from service.qdrant_service import search_file_documents_qdrant
from contextlib import asynccontextmanager
import shutil

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Initializing Qdrant...")
    create_collection()
    print("Qdrant collection initialized successfully")

    yield

    print("Application shutting down")


app = FastAPI(lifespan=lifespan)

FRONTEND_ORIGIN = "https://ai-powered-github-analyzer-w58b.vercel.app"

ALLOWED_ORIGINS = [
    FRONTEND_ORIGIN,
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

print("Allowed origins:", ALLOWED_ORIGINS)

class RepoRequest(BaseModel):
    repo_url: HttpUrl

class ChatRequest(BaseModel):
    repo_name: str
    user_query: str
    

load_dotenv()
CLIENT_ID = os.getenv("CLIENT_ID")
REPO_PATH=""
FRONTEND_CALLBACK_URL = os.getenv(
    "FRONTEND_CALLBACK_URL",
    "http://localhost:5173/getRepo"
)


@app.post("/analyze")
async def analyze_github_repo(data: RepoRequest):

    repo_path = None

    try:
        repo_url = str(data.repo_url)

        if not repo_url.startswith("https://github.com/"):
            raise HTTPException(
                status_code=400,
                detail="Invalid GitHub URL"
            )

        repo_name, repo_path = clone_repo(repo_url)

        analysis = directory_traverse(repo_path)

        chunks = create_file_documents(repo_path)

        embedded_chunks = embed_chunks(chunks)

        upsert_file_documents(repo_name, embedded_chunks)

        return {
            "message": "Repo analyzed successfully",
            "repo_name": repo_name,
            "analysis": analysis,
            "chunks_count": len(chunks)
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    finally:
        if repo_path and os.path.exists(repo_path):
            shutil.rmtree(repo_path, ignore_errors=True)
            print("Temporary repository deleted:", repo_path)

@app.get("/ai-insights")
async def ai_insights(repo_name: str):
    try:
        repo_path = f"repos/{repo_name}"
        content = get_imp_file_content(repo_path)
        prompt=build_prompt(content)
        reponse=generate_ai_insights(prompt)
        ai_insights=polish_response(reponse)
        return {
            "repo_name": repo_name,
            "ai_insights": ai_insights
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
@app.post("/chat")
async def chat_with_repo(data: ChatRequest):
    try:
        context = search_file_documents_qdrant(data.repo_name, data.user_query, top_k=10)

        print("Loaded chunks:", type(context))

        print("Search completed")

        clean_context = clean_chunks(context)

        print("Clean completed")
        prompt = build_chat_prompt(clean_context, data.user_query)
        print(type(prompt))
        print(prompt)
        print("Prompt completed")

        response = generate_ai_insights(prompt)

        print("LLM completed")
        answer = polish_chat_response(response)
        return {"answer": answer}

    except Exception as e:
        print("ERROR:", repr(e))
        raise

@app.get("/auth/github/login")
async def github_login():
    if not CLIENT_ID:
        raise HTTPException(
            status_code=500,
            detail="GitHub CLIENT_ID is not configured"
        )

    github_url = (
        "https://github.com/login/oauth/authorize"
        f"?client_id={CLIENT_ID}&scope=repo"
    )

    return RedirectResponse(github_url)



CLIENT_SECRET = os.getenv("CLIENT_SECRET")

@app.get("/auth/github/callback")
def github_callback(code: str):
    token_url = "https://github.com/login/oauth/access_token"

    response = requests.post(
        token_url,
        headers={"Accept": "application/json"},
        data={
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "code": code,
        },
    )

    token_data = response.json()
    access_token = token_data.get("access_token")  # 👈 ADD THIS

    return   RedirectResponse(f"{FRONTEND_CALLBACK_URL}?token={access_token}")

@app.get("/repos")
def get_all_repos(token: str):
    all_repos = []
    
    page = 1

    while True:
        response = requests.get(
            "https://api.github.com/user/repos",
            headers={"Authorization": f"Bearer {token}"},
            params={"per_page": 100, "page": page}
        )

        data = response.json()

        if not data:
            break

        all_repos.extend(data)
        page += 1

    only_repo_names=[repo["name"] for repo in all_repos]

    return only_repo_names

@app.get("/")
async def root():
    return {
        "message": "AI Powered GitHub Analyzer is running"
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy"
    }