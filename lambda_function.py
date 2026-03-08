import json
import requests
from bs4 import BeautifulSoup
import boto3
import datetime

s3 = boto3.client('s3')
BUCKET_NAME = 'autonews2025'  # 🔁 Change this to your S3 bucket

def extract_text_from_url(url):
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')

        # Attempt to get main content
        paragraphs = soup.find_all('p')
        text = "\n".join(p.get_text() for p in paragraphs if len(p.get_text()) > 50)
        return text.strip()
    except Exception as e:
        print(f"Failed to extract content from {url}: {e}")
        return None

def lambda_handler(event, context):
    print("Fetching top Hacker News posts...")

    top_ids_url = "https://hacker-news.firebaseio.com/v0/topstories.json"
    top_ids = requests.get(top_ids_url).json()[:5]

    enriched_stories = []

    for post_id in top_ids:
        story_url = f"https://hacker-news.firebaseio.com/v0/item/{post_id}.json"
        story = requests.get(story_url).json()
        
        title = story.get("title", "No Title")
        url = story.get("url", f"https://news.ycombinator.com/item?id={post_id}")
        print(f"Processing: {title}")

        article_text = extract_text_from_url(url)
        if not article_text:
            continue

        enriched_stories.append({
            "id": post_id,
            "title": title,
            "url": url,
            "score": story.get("score"),
            "by": story.get("by"),
            "time": story.get("time"),
            "text": article_text
        })

    # Save to S3
    timestamp = datetime.datetime.utcnow().isoformat()
    filename = f"hackernews/stories_{timestamp}.json"

    s3.put_object(
        Bucket=BUCKET_NAME,
        Key=filename,
        Body=json.dumps(enriched_stories, indent=2),
        ContentType='application/json'
    )

    print(f"Uploaded {len(enriched_stories)} stories to S3 at {filename}")
    return {"status": "ok", "count": len(enriched_stories), "file": filename}
