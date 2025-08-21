import requests
from bs4 import BeautifulSoup
import mysql.connector

# ---------------------------
# Step 0: Setup MySQL DB
# ---------------------------
conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="password",
    database="summarizer"
)
cursor = conn.cursor()

# ---------------------------
# Step 1: Get main page
# ---------------------------
MAIN_URL = "https://www.onlinekhabar.com/content/news/rastiya"
response = requests.get(MAIN_URL)
response.encoding = "utf-8"  # ensures Nepali text is handled
soup = BeautifulSoup(response.text, "html.parser")

# ---------------------------
# Step 2: Get all article links (limit to 5)
# ---------------------------
main_div = soup.find("div", id="content")
article_blocks = main_div.find_all("div", class_="ok-news-post")

article_urls = []
for block in article_blocks:
    a_tag = block.find("a", href=True)
    if a_tag:
        article_urls.append(a_tag["href"])

print("Found URLs:", article_urls)

# ---------------------------
# Step 3: Visit each article URL & store content
# ---------------------------
for url in article_urls:
    resp = requests.get(url)
    resp.encoding = "utf-8"
    article_soup = BeautifulSoup(resp.content, "html.parser")

    content_div = article_soup.find("div", class_="ok18-single-post-content-wrap")
    if content_div:
        # Remove AI summary if present
        ai_summary = content_div.find("div", class_="ai_summary_block")
        if ai_summary:
            ai_summary.decompose()

        # Get all paragraph texts
        paragraphs = content_div.find_all("p")
        article_text = "\n".join(p.get_text(strip=True) for p in paragraphs)

        # Get title
        title_tag = article_soup.find("h1") or article_soup.find("h2")  # fallback
        title = title_tag.get_text(strip=True) if title_tag else "No Title"

        # Store in MySQL
        cursor.execute(
            "INSERT INTO articles (title, url, content) VALUES (%s, %s, %s)",
            (title, url, article_text)
        )
        conn.commit()

        print(f"Saved article: {title}")

conn.close()
print("All done. Articles stored in MySQL database 'summarizer'")
