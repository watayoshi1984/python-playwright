# Playwright 上級者向けテクニック集

このドキュメントでは、Playwright を使用した高度なスクレイピングや自動化テクニックを解説します。非同期処理、プロキシ設定、ネットワークインターセプト、動的コンテンツ処理など、実践的な応用テクニックを詳しく説明します。

## 目次
- [Playwright 上級者向けテクニック集](#playwright-上級者向けテクニック集)
  - [目次](#目次)
  - [1. 非同期処理と並列実行](#1-非同期処理と並列実行)
    - [実装例](#実装例)
    - [注意点](#注意点)
  - [2. プロキシと認証の高度な設定](#2-プロキシと認証の高度な設定)
    - [実装例](#実装例-1)
    - [高度なプロキシ管理](#高度なプロキシ管理)
  - [3. カスタムルートとネットワークインターセプト](#3-カスタムルートとネットワークインターセプト)
    - [実装例](#実装例-2)
  - [4. 動的コンテンツと AJAX の処理](#4-動的コンテンツと-ajax-の処理)
    - [実装例](#実装例-3)
  - [5. カスタムブラウザコンテキストとページ管理](#5-カスタムブラウザコンテキストとページ管理)
    - [実装例](#実装例-4)
  - [まとめ](#まとめ)

## 1. 非同期処理と並列実行

Playwright は非同期処理を前提として設計されています。複数のページやサイトを並列で処理することで、効率的なスクレイピングが可能です。

### 実装例

```python
import asyncio
from playwright.async_api import async_playwright

async def scrape_page(url):
    """単一ページをスクレイピング"""
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        try:
            await page.goto(url)
            title = await page.title()
            return {'url': url, 'title': title}
        finally:
            await browser.close()

async def scrape_multiple_pages(urls):
    """複数ページを並列でスクレイピング"""
    tasks = [scrape_page(url) for url in urls]
    results = await asyncio.gather(*tasks)
    return results

# 使用例
urls = [
    'https://www.python.org/',
    'https://playwright.dev/',
    'https://example.com/'
]
results = asyncio.run(scrape_multiple_pages(urls))
print(results)
```

### 注意点
- 同時実行数を制限してリソースを管理する
- エラーハンドリングを適切に実装する

## 2. プロキシと認証の高度な設定

IP ブロックを回避したり、特定の地域からのアクセスをシミュレートするためにプロキシを使用します。

### 実装例

```python
from playwright.async_api import async_playwright

async def scrape_with_proxy(url, proxy):
    """プロキシを使用してスクレイピング"""
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            proxy={
                "server": proxy["server"],
                "username": proxy.get("username"),
                "password": proxy.get("password")
            }
        )
        page = await browser.new_page()
        try:
            await page.goto(url)
            title = await page.title()
            return title
        finally:
            await browser.close()

# 使用例
proxy = {
    "server": "http://proxy.example.com:8080",
    "username": "user",
    "password": "pass"
}
title = asyncio.run(scrape_with_proxy("https://example.com", proxy))
print(title)
```

### 高度なプロキシ管理

```python
import random

class ProxyManager:
    def __init__(self, proxies):
        self.proxies = proxies
        self.current_index = 0
    
    def get_proxy(self):
        """ラウンドロビン方式でプロキシを取得"""
        proxy = self.proxies[self.current_index]
        self.current_index = (self.current_index + 1) % len(self.proxies)
        return proxy

# 使用例
proxies = [
    {"server": "http://proxy1.example.com:8080"},
    {"server": "http://proxy2.example.com:8080"},
]
proxy_manager = ProxyManager(proxies)
current_proxy = proxy_manager.get_proxy()
```

## 3. カスタムルートとネットワークインターセプト

特定のリクエストをブロックしたり、レスポンスをモックしたりして、スクレイピングを最適化できます。

### 実装例

```python
from playwright.async_api import async_playwright

async def intercept_requests():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        
        # 画像リクエストをブロック
        await page.route("**/*.{png,jpg,jpeg}", lambda route: route.abort())
        
        # APIレスポンスをモック
        await page.route("**/api/data", lambda route: route.fulfill(
            status=200,
            content_type="application/json",
            body='{"message": "mocked response"}'
        ))
        
        await page.goto("https://example.com")
        # スクレイピング処理
        await browser.close()

# 実行
asyncio.run(intercept_requests())
```

## 4. 動的コンテンツと AJAX の処理

JavaScript で動的に読み込まれるコンテンツを待機・処理する方法を説明します。

### 実装例

```python
from playwright.async_api import async_playwright

async def scrape_dynamic_content():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.goto("https://example.com")
        
        # 特定の要素が表示されるまで待機
        await page.wait_for_selector("#dynamic-content")
        
        # AJAXリクエストの完了を待機
        await page.wait_for_load_state("networkidle")
        
        # コンテンツを取得
        content = await page.text_content("#dynamic-content")
        print(content)
        await browser.close()

# 実行
asyncio.run(scrape_dynamic_content())
```

## 5. カスタムブラウザコンテキストとページ管理

再利用可能なブラウザ設定をカプセル化し、効率的にページを管理します。

### 実装例

```python
from playwright.async_api import async_playwright

class CustomBrowserContext:
    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.browser = None
        self.context = None
    
    async def __aenter__(self):
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch()
        self.context = await self.browser.new_context(**self.kwargs)
        return self.context
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        await self.playwright.stop()

# 使用例
async def main():
    context_kwargs = {
        "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "viewport": {"width": 1920, "height": 1080}
    }
    
    async with CustomBrowserContext(**context_kwargs) as context:
        page = await context.new_page()
        await page.goto("https://example.com")
        title = await page.title()
        print(title)

# 実行
asyncio.run(main())
```

## まとめ

これらの高度なテクニックを活用することで、Playwright を用いた効率的で信頼性の高いスクレイピングや自動化が可能になります。実装する際には以下の点に注意してください：

1. 非同期処理の複雑性を適切に管理する
2. リソース使用量（メモリ、CPU、ネットワーク）を監視する
3. エラーハンドリングを徹底する
4. 法的および倫理的な考慮事項を遵守する

実際のプロジェクトでは、これらのテクニックを段階的に導入し、テストを重ねながら最適化していくことをお勧めします。