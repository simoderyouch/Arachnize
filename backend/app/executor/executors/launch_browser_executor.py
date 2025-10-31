from playwright.async_api import async_playwright
from .base_executor import BaseExecutor
from typing import Dict, Any

class LaunchBrowserExecutor(BaseExecutor):
    """Launch browser and navigate to URL - migrated from LaunchBrowserExecutor.ts"""
    
    async def execute(self, environment, node_data: Dict[str, Any]) -> bool:
        try:
            # Get Website URL from node data inputs
            website_url = node_data.get("data", {}).get("inputs", {}).get("Website Url")
            
            if not website_url:
                environment.log.error("Website URL is required")
                return False

            environment.log.info(f"Launching browser for URL: {website_url}")
            
            # Launch browser using Playwright
            playwright = await async_playwright().start()
            browser = await playwright.chromium.launch(
                headless=True,
                args=["--no-sandbox", "--disable-dev-shm-usage"]
            )
            
            environment.log.info("Browser started successfully")
            environment.set_playwright(playwright)  # Store playwright for cleanup
            environment.set_browser(browser)
            
            # Create new page and navigate
            page = await browser.new_page()
            await page.goto(website_url)
            environment.set_page(page)
            
            environment.log.info(f"Opened page at: {website_url}")
            
            # Set output
            environment.set_output("Web page", "browser_instance")
            
            return True
            
        except Exception as e:
            environment.log.error(f"Failed to launch browser: {str(e)}")
            return False