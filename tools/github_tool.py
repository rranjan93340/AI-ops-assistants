import httpx
from typing import Dict, Any
from tools.base_tool import BaseTool, ToolParameter
from config.settings import settings

class GitHubTool(BaseTool):
    """Tool for interacting with GitHub API"""
    
    def __init__(self):
        self.base_url = "https://api.github.com"
        self.headers = {
            "Authorization": f"Bearer {settings.github_token}",
            "Accept": "application/vnd.github.v3+json"
        }
    
    @property
    def name(self) -> str:
        return "github"
    
    @property
    def description(self) -> str:
        return "Search GitHub repositories and get repository information"
    
    @property
    def parameters(self) -> Dict[str, ToolParameter]:
        return {
            "action": ToolParameter(
                name="action",
                description="Action to perform: 'search_repos' or 'get_repo'",
                required=True,
                type="string"
            ),
            "query": ToolParameter(
                name="query",
                description="Search query for repositories",
                required=False,
                type="string"
            ),
            "owner": ToolParameter(
                name="owner",
                description="Repository owner username",
                required=False,
                type="string"
            ),
            "repo": ToolParameter(
                name="repo",
                description="Repository name",
                required=False,
                type="string"
            ),
            "language": ToolParameter(
                name="language",
                description="Programming language filter",
                required=False,
                type="string"
            ),
            "sort": ToolParameter(
                name="sort",
                description="Sort criteria: stars, forks, updated",
                required=False,
                type="string"
            ),
            "per_page": ToolParameter(
                name="per_page",
                description="Number of results per page",
                required=False,
                type="integer"
            )
        }
    
    async def execute(self, **kwargs) -> Dict[str, Any]:
        self.validate_parameters(**kwargs)
        
        action = kwargs.get("action")
        
        if action == "search_repos":
            return await self._search_repositories(**kwargs)
        elif action == "get_repo":
            return await self._get_repository(**kwargs)
        else:
            raise ValueError(f"Unknown action: {action}")
    
    async def _search_repositories(self, **kwargs) -> Dict[str, Any]:
        """Search GitHub repositories"""
        query_parts = []
        
        if "query" in kwargs:
            query_parts.append(kwargs["query"])
        if "language" in kwargs:
            query_parts.append(f"language:{kwargs['language']}")
        
        search_query = " ".join(query_parts)
        params = {
            "q": search_query,
            "sort": kwargs.get("sort", "stars"),
            "per_page": kwargs.get("per_page", 10)
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/search/repositories",
                params=params,
                headers=self.headers,
                timeout=30.0
            )
            response.raise_for_status()
            data = response.json()
            
            # Format results
            repos = []
            for item in data.get("items", [])[:5]:  # Limit to 5 results
                repos.append({
                    "name": item["full_name"],
                    "description": item.get("description", ""),
                    "stars": item["stargazers_count"],
                    "forks": item["forks_count"],
                    "url": item["html_url"],
                    "language": item.get("language", ""),
                    "updated_at": item["updated_at"]
                })
            
            return {
                "total_count": data.get("total_count", 0),
                "repositories": repos
            }
    
    async def _get_repository(self, **kwargs) -> Dict[str, Any]:
        """Get specific repository information"""
        if "owner" not in kwargs or "repo" not in kwargs:
            raise ValueError("Both owner and repo parameters are required")
        
        owner = kwargs["owner"]
        repo = kwargs["repo"]
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/repos/{owner}/{repo}",
                headers=self.headers,
                timeout=30.0
            )
            response.raise_for_status()
            data = response.json()
            
            return {
                "name": data["full_name"],
                "description": data.get("description", ""),
                "stars": data["stargazers_count"],
                "forks": data["forks_count"],
                "watchers": data["watchers_count"],
                "language": data.get("language", ""),
                "license": data.get("license", {}).get("name") if data.get("license") else None,
                "created_at": data["created_at"],
                "updated_at": data["updated_at"],
                "url": data["html_url"]
            }