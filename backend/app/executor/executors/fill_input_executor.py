from .base_executor import BaseExecutor
from typing import Dict, Any

class FillInputExecutor(BaseExecutor):
    """Fill input field on the page"""
    
    async def execute(self, environment, node_data: Dict[str, Any]) -> bool:
        try:
            page = environment.get_page()
            selector = environment.get_input("Selector")
            value = environment.get_input("Value")
            
            if not page:
                environment.log.error("No browser page available")
                return False
                
            if not selector:
                environment.log.error("Selector is required")
                return False
                
            if not value:
                environment.log.error("Value is required")
                return False
            
            environment.log.info(f"Filling input {selector} with value: {value}")
            
            # Fill the input
            await page.fill(selector, value)
            
            # Set output (pass through the browser instance)
            environment.set_output("Web page", "browser_instance")
            environment.log.info(f"Successfully filled input {selector}")
            
            return True
            
        except Exception as e:
            environment.log.error(f"Failed to fill input: {str(e)}")
            return False