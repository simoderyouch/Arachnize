from .base_executor import BaseExecutor
from typing import Dict, Any

class PageToHtmlExecutor(BaseExecutor):
    """Get HTML content from current page"""
    
    async def execute(self, environment, node_data: Dict[str, Any]) -> bool:
        try:
            page = environment.get_page()
            
            if not page:
                environment.log.error("No browser page available")
                return False
            
            environment.log.info("Getting page HTML content")
            
            # Get page HTML
            html_content = await page.content()
            
            # Set output
            environment.set_output("Html", html_content)
            environment.log.info(f"Extracted HTML content ({len(html_content)} characters)")
            
            return True
            
        except Exception as e:
            environment.log.error(f"Failed to get page HTML: {str(e)}")
            return False