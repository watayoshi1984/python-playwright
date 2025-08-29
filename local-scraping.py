# ==============================================================================
# セクション1: ライブラリのインポート
# ==============================================================================
import logging
import asyncio
import pandas as pd
from bs4 import BeautifulSoup
from datetime import datetime
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError

# ログ設定
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


# ==============================================================================
# セクション2: メイン処理
# ==============================================================================

async def main():
    async with async_playwright() as p:
        browser = None
        page = None
        try:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/98.0.4758.102 Safari/537.36',
                viewport={'width': 1920, 'height': 1080}
            )
            page = await context.new_page()
            logging.info("Playwrightのセットアップが完了しました。")

            await page.goto("https://www.python.org/", timeout=60000)
            logging.info(f"'{await page.title()}' にアクセスしました。")

            await page.locator("#news > a").click(force=True)
            await page.wait_for_url("**/blogs/")
            logging.info(f"ニュース一覧ページ ({page.url}) に遷移しました。")

            await page.locator('xpath=//*[@id="content"]/div/section/div/div[1]/div/p/a').click()
            await page.wait_for_url(lambda url: "blog.python.org" in url or "pythoninsider.blogspot.com" in url)
            logging.info(f"ブログサイト ({page.url}) に正常に遷移しました。")

            is_mobile_site = 'pythoninsider.blogspot.com' in page.url
            if is_mobile_site:
                logging.info(">>> モバイル版ブログサイトのスクレイピングを開始します。")
            else:
                logging.info(">>> PC版ブログサイトのスクレイピングを開始します。")

            news_data = []
            MAX_PAGES = 10

            for i in range(MAX_PAGES):
                logging.info(f"--- ページ {i + 1} のデータを取得します ---")
                await page.wait_for_selector(".blog-posts")
                html = await page.content()
                soup = BeautifulSoup(html, 'lxml')

                page_articles_found = 0

                def format_date(date_str):
                    try:
                        date_obj = datetime.strptime(date_str, "%A, %B %d, %Y")
                        return date_obj.strftime("%Y-%m-%d")
                    except ValueError:
                        return date_str

                post_containers = soup.select(".blog-posts > div.date-outer")
                for container in post_containers:
                    date_tag = container.select_one("h2.date-header span")
                    date_str = date_tag.get_text(strip=True) if date_tag else "日付不明"
                    formatted_date = format_date(date_str)
                    articles = container.select("div.post-outer")
                    for article in articles:
                        title_tag = article.select_one("h3.post-title a")
                        if title_tag:
                            title = title_tag.get_text(strip=True)
                            if title and not any(d['タイトル'] == title for d in news_data):
                                news_data.append({'投稿日': formatted_date, 'タイトル': title})
                                page_articles_found += 1

                logging.info(f"このページから新たに {page_articles_found} 件の記事を取得しました。")
                if page_articles_found == 0 and i > 0:
                    logging.info("新たな記事がなかったため、最終ページと判断し、処理を終了します。")
                    break

                if i < MAX_PAGES - 1:
                    try:
                        await page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
                        await page.wait_for_timeout(1000)

                        next_button_locator_str = "#blog-pager-older-link" if is_mobile_site else "#Blog1_blog-pager-older-link"
                        next_button = page.locator(next_button_locator_str)

                        if await next_button.count() > 0:
                            await next_button.click()
                            logging.info(f"次のページ({i + 2}ページ目)へ遷移します...")
                            await page.wait_for_load_state('domcontentloaded')
                        else:
                            logging.info("「Older Posts」ボタンがDOM内に見つかりませんでした。ここで取得を終了します。")
                            break
                    except PlaywrightTimeoutError:
                        logging.info("「Older Posts」ボタンの操作でタイムアウトしました。ここで取得を終了します。")
                        break

            logging.info(f"合計 {len(news_data)} 件のニュースを取得しました。")
            if news_data:
                df = pd.DataFrame(news_data, columns=['投稿日', 'タイトル'])
                csv_filename = 'python_blog_news_playwright.csv'
                df.to_csv(csv_filename, index=False, encoding='utf-8-sig')
                logging.info(f"取得したデータを'{csv_filename}'に保存しました。")
            else:
                logging.warning("取得できたニュースがなかったため、CSVファイルは作成されませんでした。")

        except Exception as e:
            logging.error(f"処理中に予期せぬエラーが発生しました: {e}", exc_info=True)
            if page:
                error_filename = 'error_screenshot_playwright.png'
                await page.screenshot(path=error_filename)
                logging.info(f"エラースクリーンショットを'{error_filename}'に保存しました。")
        finally:
            if browser:
                await browser.close()
            logging.info("処理が終了しました。")


if __name__ == "__main__":
    asyncio.run(main())