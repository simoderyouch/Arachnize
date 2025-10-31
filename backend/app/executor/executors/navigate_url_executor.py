from .base_executor import BaseExecutor
from typing import Dict, Any

class NavigateUrlExecutor(BaseExecutor):
    """Navigate to a new URL"""
    
    async def execute(self, environment, node_data: Dict[str, Any]) -> bool:
        try:
            page = environment.get_page()
            url = environment.get_input("URL")
            
            if not page:
                environment.log.error("No browser page available")
                return False
                
            if not url:
                environment.log.error("URL is required")
                return False
            
            environment.log.info(f"Navigating to URL: {url}")
            
            # Navigate to the URL
            await page.goto(url)
            
            # Set output (pass through the browser instance)
            environment.set_output("Web page", "browser_instance")
            environment.log.info(f"Successfully navigated to {url}")
            
            return True
            
        except Exception as e:
            environment.log.error(f"Failed to navigate to URL: {str(e)}")
            return False