from .base_executor import BaseExecutor
from typing import Dict, Any

class WaitElementExecutor(BaseExecutor):
    """Wait for element to appear or disappear"""
    
    async def execute(self, environment, node_data: Dict[str, Any]) -> bool:
        try:
            page = environment.get_page()
            selector = environment.get_input("Selector")
            visibility = environment.get_input("Visibility")
            
            if not page:
                environment.log.error("No browser page available")
                return False
                
            if not selector:
                environment.log.error("Selector is required")
                return False
            
            if not visibility:
                visibility = "visible"  
            
            environment.log.info(f"Waiting for element {selector} to be {visibility}")
            
            # Wait for element based on visibility setting
            if visibility == "visible":
                await page.wait_for_selector(selector, state="visible", timeout=30000)
            else:
                await page.wait_for_selector(selector, state="hidden", timeout=30000)
            
            # Set output (pass through the browser instance)
            environment.set_output("Web page", "browser_instance")
            environment.log.info(f"Element {selector} is now {visibility}")
            
            return True
            
        except Exception as e:
            environment.log.error(f"Failed to wait for element: {str(e)}")
            return False