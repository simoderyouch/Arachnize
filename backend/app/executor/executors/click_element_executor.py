from .base_executor import BaseExecutor
from typing import Dict, Any

class ClickElementExecutor(BaseExecutor):
    """Click element on the page"""
    
    async def execute(self, environment, node_data: Dict[str, Any]) -> bool:
        try:
            page = environment.get_page()
            selector = environment.get_input("Selector")
            
            if not page:
                environment.log.error("No browser page available")
                return False
                
            if not selector:
                environment.log.error("Selector is required")
                return False
            
            environment.log.info(f"Clicking element: {selector}")
            
            # Click the element
            await page.click(selector)
            
            # Set output (pass through the browser instance)
            environment.set_output("Web page", "browser_instance")
            environment.log.info(f"Successfully clicked element {selector}")
            
            return True
            
        except Exception as e:
            environment.log.error(f"Failed to click element: {str(e)}")
            return False