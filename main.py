from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
import asyncio
import json
import aiohttp
import logging
from datetime import datetime
from typing import List, Dict, Optional
import os
from dataclasses import dataclass, asdict
import yaml
from contextlib import asynccontextmanager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class PullRequest:
    id: int
    title: str
    author: str
    repo: str
    branch: str
    status: str  # open, merged, closed
    created_at: str
    updated_at: str
    url: str
    mergeable: Optional[bool]
    ci_status: Optional[str]
    review_requests: List[str]
    reviews: List[Dict]
    comments_count: int
    needs_attention: bool = False


@dataclass
class Repository:
    name: str
    full_name: str
    last_commit: Dict
    url: str
    default_branch: str


class GitHubAPI:
    def __init__(self, config: Dict):
        self.config = config
        self.base_url = "https://api.github.com"

        # Use token authentication
        self.token = config.get("github_token", "")
        if self.token and self.token != "your_github_token_here":
            self.auth_type = "token"
            self.headers = {
                "Authorization": f"token {self.token}",
                "Accept": "application/vnd.github.v3+json",
            }
            logger.info("GitHub token authentication configured")
        else:
            # No authentication
            logger.warning("No valid GitHub token provided. Using unauthenticated requests (limited API access).")
            self.auth_type = "none"
            self.headers = {"Accept": "application/vnd.github.v3+json"}

    async def fetch_data(self, session: aiohttp.ClientSession, url: str) -> Dict:
        try:
            async with session.get(url, headers=self.headers) as response:
                if response.status == 200:
                    return await response.json()
                elif response.status == 404:
                    logger.error(f"Repository not found (404): {url}")
                    logger.error("This could be due to:")
                    logger.error("1. Repository doesn't exist")
                    logger.error("2. Repository is private and you don't have access")
                    logger.error("3. Authentication issues")
                    return {}
                elif response.status == 401:
                    logger.error(f"Authentication failed (401): {url}")
                    logger.error("Please check your GitHub token or repository access")
                    return {}
                elif response.status == 403:
                    logger.error(f"Access denied (403): {url}")
                    logger.error("Repository might be private or token lacks permissions")
                    return {}
                elif response.status == 429:
                    logger.warning(f"Rate limit exceeded (429): {url}")
                    logger.warning("Waiting before retrying...")
                    await asyncio.sleep(60)  # Wait 1 minute
                    return {}
                else:
                    logger.error(f"API request failed: {response.status} - {url}")
                    return {}
        except Exception as e:
            logger.error(f"Error fetching data from {url}: {e}")
            return {}

    async def get_pull_requests(self, session: aiohttp.ClientSession, repo: str) -> List[PullRequest]:
        url = f"{self.base_url}/repos/{repo}/pulls?state=open&sort=updated&direction=desc"
        data = await self.fetch_data(session, url)

        prs = []
        if isinstance(data, list):
            for pr_data in data:
                # Get CI status
                ci_status = None
                if pr_data.get("statuses_url"):
                    status_data = await self.fetch_data(session, pr_data["statuses_url"])
                    if isinstance(status_data, list) and status_data:
                        ci_status = status_data[0].get("state", "unknown")

                # Get reviews
                reviews_url = f"{self.base_url}/repos/{repo}/pulls/{pr_data['number']}/reviews"
                reviews_data = await self.fetch_data(session, reviews_url)
                reviews = reviews_data if isinstance(reviews_data, list) else []

                # Determine if needs attention
                ci_failure = ci_status == "failure"
                has_review_requests = len(pr_data.get("requested_reviewers", [])) > 0
                has_changes_requested = any(review.get("state") == "changes_requested" for review in reviews)
                needs_attention = ci_failure or has_review_requests or has_changes_requested

                pr = PullRequest(
                    id=pr_data["number"],
                    title=pr_data["title"],
                    author=pr_data["user"]["login"],
                    repo=repo.split("/")[-1],
                    branch=pr_data["head"]["ref"],
                    status=pr_data["state"],
                    created_at=pr_data["created_at"],
                    updated_at=pr_data["updated_at"],
                    url=pr_data["html_url"],
                    mergeable=pr_data.get("mergeable"),
                    ci_status=ci_status,
                    review_requests=[r["login"] for r in pr_data.get("requested_reviewers", [])],
                    reviews=reviews,
                    comments_count=pr_data.get("comments", 0),
                    needs_attention=needs_attention,
                )
                prs.append(pr)

        return prs

    async def get_repository_info(self, session: aiohttp.ClientSession, repo: str) -> Optional[Repository]:
        repo_url = f"{self.base_url}/repos/{repo}"
        repo_data = await self.fetch_data(session, repo_url)

        if not repo_data:
            return None

        # Get latest commit
        commits_url = f"{self.base_url}/repos/{repo}/commits"
        commits_data = await self.fetch_data(session, commits_url)
        latest_commit = {}
        if isinstance(commits_data, list) and commits_data:
            latest_commit = {
                "sha": commits_data[0]["sha"][:7],
                "message": commits_data[0]["commit"]["message"].split("\n")[0],
                "author": commits_data[0]["commit"]["author"]["name"],
                "date": commits_data[0]["commit"]["author"]["date"],
            }

        return Repository(
            name=repo_data["name"],
            full_name=repo_data["full_name"],
            last_commit=latest_commit,
            url=repo_data["html_url"],
            default_branch=repo_data["default_branch"],
        )


class DashboardManager:
    def __init__(self):
        self.config = self.load_config()
        self.github_api = GitHubAPI(self.config)
        self.connected_clients = set()
        self.last_update = None
        self.cached_data = {}

    def load_config(self) -> Dict:
        config_path = "config.yaml"
        config = {}

        # Load from YAML file if it exists
        if os.path.exists(config_path):
            with open(config_path, "r") as f:
                config = yaml.safe_load(f)

        # Set default values if not provided
        if "github_token" not in config:
            config["github_token"] = "your_github_token_here"

        if "repositories" not in config:
            config["repositories"] = [
                "octocat/Hello-World",
                # Add your repositories here
            ]

        if "team_members" not in config:
            config["team_members"] = [
                "octocat",
                # Add your team members here
            ]

        if "refresh_interval" not in config:
            config["refresh_interval"] = 300  # 5 minutes

        if "port" not in config:
            config["port"] = 8000

        return config

    async def fetch_all_data(self) -> Dict:
        async with aiohttp.ClientSession() as session:
            tasks = []

            # Fetch PRs for each repository with delay to avoid rate limiting
            for i, repo in enumerate(self.config["repositories"]):
                tasks.append(self.github_api.get_pull_requests(session, repo))
                if i > 0 and i % 5 == 0:  # Add delay every 5 requests
                    await asyncio.sleep(1)

            # Fetch repository info with delay
            for i, repo in enumerate(self.config["repositories"]):
                tasks.append(self.github_api.get_repository_info(session, repo))
                if i > 0 and i % 5 == 0:  # Add delay every 5 requests
                    await asyncio.sleep(1)

            results = await asyncio.gather(*tasks, return_exceptions=True)

            # Process results
            all_prs = []
            repositories = []

            num_repos = len(self.config["repositories"])

            # First half are PRs
            for i, result in enumerate(results[:num_repos]):
                if isinstance(result, list):
                    all_prs.extend(result)

            # Second half are repository info
            for i, result in enumerate(results[num_repos:]):
                if isinstance(result, Repository):
                    repositories.append(result)

            # Sort repositories by latest commit date (newest first)
            repositories.sort(key=lambda repo: repo.last_commit.get("date", ""), reverse=True)

            # Filter PRs by team members
            team_prs = [pr for pr in all_prs if pr.author in self.config["team_members"]]

            data = {
                "pull_requests": [asdict(pr) for pr in all_prs],
                "team_pull_requests": [asdict(pr) for pr in team_prs],
                "repositories": [asdict(repo) for repo in repositories],
                "last_updated": datetime.now().isoformat(),
                "stats": {
                    "total_prs": len(all_prs),
                    "team_prs": len(team_prs),
                    "needs_attention": len([pr for pr in all_prs if pr.needs_attention]),
                },
            }

            self.cached_data = data
            return data

    async def broadcast_update(self, data: Dict):
        if self.connected_clients:
            message = json.dumps(data)
            disconnected = set()

            for websocket in self.connected_clients:
                try:
                    await websocket.send_text(message)
                except Exception:
                    disconnected.add(websocket)

            # Remove disconnected clients
            self.connected_clients -= disconnected

    async def start_monitoring(self):
        while True:
            try:
                logger.info("Fetching latest data...")
                data = await self.fetch_all_data()
                await self.broadcast_update(data)
                logger.info(f"Data updated. Connected clients: {len(self.connected_clients)}")
            except Exception as e:
                logger.error(f"Error during monitoring: {e}")

            await asyncio.sleep(self.config["refresh_interval"])


dashboard_manager = DashboardManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    asyncio.create_task(dashboard_manager.start_monitoring())
    yield
    # Shutdown
    # Add any cleanup code here if needed


# Initialize FastAPI app with lifespan
app = FastAPI(title="Git Team Dashboard", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    dashboard_manager.connected_clients.add(websocket)

    # Send cached data immediately
    if dashboard_manager.cached_data:
        await websocket.send_text(json.dumps(dashboard_manager.cached_data))

    try:
        while True:
            # Keep connection alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        dashboard_manager.connected_clients.discard(websocket)


@app.get("/api/data")
async def get_data():
    if not dashboard_manager.cached_data:
        data = await dashboard_manager.fetch_all_data()
        return data
    return dashboard_manager.cached_data


@app.get("/api/config")
async def get_config():
    return {
        "repositories": dashboard_manager.config["repositories"],
        "team_members": dashboard_manager.config["team_members"],
        "refresh_interval": dashboard_manager.config["refresh_interval"],
    }


@app.get("/api/filtered-data")
async def get_filtered_data(
    author: str = None,
    repo: str = None,
    status: str = None,
    needs_attention: bool = None,
):
    """Get filtered pull requests based on query parameters"""
    if not dashboard_manager.cached_data:
        data = await dashboard_manager.fetch_all_data()
    else:
        data = dashboard_manager.cached_data

    filtered_prs = data.get("pull_requests", [])

    # Apply filters
    if author:
        filtered_prs = [pr for pr in filtered_prs if author.lower() in pr["author"].lower()]

    if repo:
        filtered_prs = [pr for pr in filtered_prs if repo.lower() in pr["repo"].lower()]

    if status:
        if status == "needs_attention":
            filtered_prs = [pr for pr in filtered_prs if pr["needs_attention"]]
        elif status == "success":
            filtered_prs = [pr for pr in filtered_prs if pr["ci_status"] == "success"]
        elif status == "failure":
            filtered_prs = [pr for pr in filtered_prs if pr["ci_status"] == "failure"]
        elif status == "pending":
            filtered_prs = [pr for pr in filtered_prs if pr["ci_status"] not in ["success", "failure"]]

    if needs_attention is not None:
        filtered_prs = [pr for pr in filtered_prs if pr["needs_attention"] == needs_attention]

    return {
        "pull_requests": filtered_prs,
        "repositories": data.get("repositories", []),
        "last_updated": data.get("last_updated"),
        "stats": {
            "total_prs": len(filtered_prs),
            "team_prs": len([pr for pr in filtered_prs if pr["author"] in dashboard_manager.config["team_members"]]),
            "needs_attention": len([pr for pr in filtered_prs if pr["needs_attention"]]),
        },
    }


@app.post("/api/config")
async def update_config(config_data: Dict):
    # Update configuration
    dashboard_manager.config.update(config_data)

    # Save to file
    with open("config.yaml", "w") as f:
        yaml.dump(dashboard_manager.config, f)

    return {"message": "Configuration updated successfully"}


@app.get("/")
async def serve_frontend():
    frontend_path = "frontend/index.html"
    if os.path.exists(frontend_path):
        return FileResponse(frontend_path)
    else:
        # Return a simple HTML page with instructions if frontend doesn't exist
        return HTMLResponse(
            content="""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Git Dashboard - Setup Required</title>
            <style>
                body { font-family: Arial, sans-serif; max-width: 800px; margin: 50px auto; padding: 20px; }
                .error { background: #fee; border: 1px solid #fcc; padding: 20px; border-radius: 5px; }
                .code { background: #f5f5f5; padding: 15px; border-radius: 3px; margin: 10px 0; }
                pre { margin: 0; }
            </style>
        </head>
        <body>
            <h1>🚧 Git Dashboard - Setup Required</h1>
            <div class="error">
                <h2>Missing Frontend Files</h2>
                <p>The frontend/index.html file is missing. Please create the frontend directory and file:</p>
                <div class="code">
                    <pre>mkdir -p frontend</pre>
                </div>
                <p>Then create the frontend/index.html file with the React dashboard code.</p>
                <p>You can find the complete HTML content in the setup instructions.</p>
                <h3>API Endpoints Available:</h3>
                <ul>
                    <li><a href="/api/data">/api/data</a> - Get dashboard data</li>
                    <li><a href="/api/config">/api/config</a> - Get configuration</li>
                    <li><strong>/ws</strong> - WebSocket for real-time updates</li>
                </ul>
            </div>
        </body>
        </html>
        """
        )


# Serve static files only if the directory exists
if os.path.exists("frontend"):
    app.mount("/static", StaticFiles(directory="frontend"), name="static")

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=dashboard_manager.config["port"])
