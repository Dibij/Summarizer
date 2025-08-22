const mysql = require('mysql2/promise');
const axios = require('axios');
const cheerio = require('cheerio');

async function main() {
    // DB connection
    const conn = await mysql.createConnection({
        host: 'localhost',
        user: 'root',
        password: 'password',
        database: 'summarizer',
        charset: 'utf8mb4'
    });

    // Create table if not exists
    await conn.execute(`
        CREATE TABLE IF NOT EXISTS articles (
            id INT AUTO_INCREMENT PRIMARY KEY,
            title TEXT,
            url VARCHAR(500) UNIQUE,
            content LONGTEXT,
            translated_content LONGTEXT,
            created_post BOOLEAN DEFAULT FALSE
        )
    `);

    // Fetch main page
    const { data: html } = await axios.get('https://www.onlinekhabar.com/content/news/rastiya');
    const $ = cheerio.load(html);

    const articleUrls = [];
    $('div.ok-news-post a[href]').each((i, el) => {
        articleUrls.push($(el).attr('href'));
    });
    console.log('Found URLs:', articleUrls);

    // Process each article
    for (const url of articleUrls) {
        const [rows] = await conn.execute('SELECT id FROM articles WHERE url = ?', [url]);
        if (rows.length > 0) {
            console.log('Skipping existing article:', url);
            continue;
        }

        try {
            const { data: articleHtml } = await axios.get(url);
            const $$ = cheerio.load(articleHtml);

            const contentDiv = $$('div.ok18-single-post-content-wrap');
            if (!contentDiv) continue;

            // Remove AI summary block if exists
            contentDiv.find('div.ai_summary_block').remove();

            const articleText = contentDiv.find('p').map((i, p) => $$(p).text()).get().join('\n');

            let title = $$('h1').text();
            if (!title) title = $$('h2').text() || 'No Title';

            await conn.execute(
                'INSERT INTO articles (title, url, content) VALUES (?, ?, ?)',
                [title, url, articleText]
            );

            console.log('Inserted new article:', title);
        } catch (err) {
            console.error('Error fetching article', url, err.message);
        }
    }

    console.log("Done. Only new articles added with 'created_post = FALSE'.");
    await conn.end();
}

main().catch(console.error);
