"""Media tools for Clippy — YouTube Search and Movie Ratings."""
import warnings
import re
from .registry import registry

@registry.register(
    name="youtube_search",
    description="Search for videos on YouTube.",
    parameters={
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "The video search query"}
        },
        "required": ["query"]
    }
)
def youtube_search(query: str) -> str:
    """Search YouTube via DuckDuckGo and return titles."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            from ddgs import DDGS
            full_query = f"site:youtube.com {query}"
            results = list(DDGS().text(full_query, max_results=3))
            
        if not results:
            return f"I couldn't find any YouTube videos for {query}."
            
        parts = []
        for r in results:
            title = r.get("title", "").replace(" - YouTube", "").strip()
            if title:
                parts.append(title)
        
        if not parts:
            return f"I found some results, but they don't look like videos."
        return "I found these videos on YouTube: " + ", ".join(parts[:3])
    except Exception as e:
        return f"YouTube search failed: {str(e)}"

@registry.register(
    name="get_movie_rating",
    description="Get the rating and summary of a movie or TV show.",
    parameters={
        "type": "object",
        "properties": {
            "title": {"type": "string", "description": "The movie or TV show title"}
        },
        "required": ["title"]
    }
)
def get_movie_rating(title: str) -> str:
    """Search for movie ratings and summaries."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            from ddgs import DDGS
            full_query = f"{title} movie IMDb rating summary"
            results = list(DDGS().text(full_query, max_results=3))
            
        if not results:
            return f"I couldn't find any information about the movie {title}."
            
        # Strategy: Concatenate snippets to get more info
        summary_parts = []
        for r in results:
            body = r.get("body", "")
            if body:
                # Basic cleaning
                body = re.sub(r'https?://\S+', '', body).strip()
                summary_parts.append(body)
        
        summary = " ".join(summary_parts)
        if not summary:
            return f"No summary available for {title}."
            
        return f"Regarding {title}: {summary[:400]}"
    except Exception as e:
        return f"Movie lookup failed: {str(e)}"
