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

# Make sure your table has a column for image URLs
cursor.execute("""
CREATE TABLE IF NOT EXISTS articles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(255),
    url VARCHAR(500),
    content LONGTEXT,
    image_url VARCHAR(500)
)
""")
conn.commit()

# ---------------------------
# Step 1: Get main page
# ---------------------------
MAIN_URL = "https://www.onlinekhabar.com/content/news/rastiya"
response = requests.get(MAIN_URL)
response.encoding = "utf-8"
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
# Step 3: Visit each article URL & store content + image URL
# ---------------------------
for url in article_urls:
    resp = requests.get(url)
    resp.encoding = "utf-8"
    article_soup = BeautifulSoup(resp.content, "html.parser")

    # Get title
    title_tag = article_soup.find("h1") or article_soup.find("h2")
    title = title_tag.get_text(strip=True) if title_tag else "No Title"

    # Get article text
    content_div = article_soup.find("div", class_="ok18-single-post-content-wrap")
    article_text = ""
    if content_div:
        ai_summary = content_div.find("div", class_="ai_summary_block")
        if ai_summary:
            ai_summary.decompose()
        paragraphs = content_div.find_all("p")
        article_text = "\n".join(p.get_text(strip=True) for p in paragraphs)

    # Get image URL from meta tag
    image_url = None
    image_meta = article_soup.find("meta", property="twitter:image")
    if image_meta and image_meta.get("content"):
        image_url = image_meta["content"]

    # Store in MySQL
    cursor.execute(
        "INSERT INTO articles (title, url, content, image_url) VALUES (%s, %s, %s, %s)",
        (title, url, article_text, image_url)
    )
    conn.commit()
    print(f"Saved article: {title}")

conn.close()
print("All done. Articles + image URLs stored in MySQL database 'summarizer'")
